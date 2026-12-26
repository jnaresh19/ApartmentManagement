import pytest

from backend.app import repository


class FakeTable:
    def __init__(self, item=None):
        self.item = item
        self.put_item_value = None

    def get_item(self, **kwargs):
        return {"Item": self.item} if self.item else {}

    def put_item(self, Item):
        self.put_item_value = Item


class FakeResource:
    def __init__(self, tables):
        self.tables = tables

    def Table(self, name):
        return self.tables[name]


class ExpenseTable:
    def __init__(self, items=None, key_name=None):
        self.items = {item[key_name]: item for item in (items or [])} if key_name else {}
        self.key_name = key_name

    def get_item(self, Key, **kwargs):
        return {"Item": self.items[Key[self.key_name]]} if Key[self.key_name] in self.items else {}

    def query(self, **kwargs):
        return {"Items": list(self.items.values())}

    def put_item(self, Item):
        self.items[Item[self.key_name]] = Item

    def delete_item(self, Key):
        self.items.pop(Key[self.key_name], None)


def make_resource(existing_charge=None, apartment_status="ACTIVE", flat=None):
    return FakeResource(
        {
            "apm-local-Apartments": FakeTable({"status": apartment_status}),
            "apm-local-Flats": FakeTable(
                flat or {
                    "flatNumber": "101",
                    "ownerId": "owner-new",
                    "ownerName": "Current Owner",
                    "status": "ACTIVE",
                }
            ),
            "apm-local-MaintenanceCharges": FakeTable(existing_charge),
        }
    )


def test_create_apartment_adds_first_flat_as_admin(monkeypatch):
    apartments_table = FakeTable()
    resource = FakeResource({"apm-local-Apartments": apartments_table})
    captured = {}
    monkeypatch.setattr(repository, "_resource", lambda: resource)
    monkeypatch.setattr(repository, "list_apartments", lambda: [])

    def fake_create_flat(apartment_id, flat_number, owner_name, email, phone, role, created_by):
        captured["flat"] = (apartment_id, flat_number, owner_name, email, phone, role, created_by)
        return {"flatId": "flat-1", "role": role}

    monkeypatch.setattr(repository, "create_flat", fake_create_flat)
    created = repository.create_apartment("Cedar Court", "A-01", "Alex Owner", "alex@example.com", "9876543210")

    apartment = apartments_table.put_item_value
    assert apartment["name"] == "Cedar Court"
    assert apartment["status"] == "ACTIVE"
    assert created["apartment"] == apartment
    assert captured["flat"] == (
        apartment["apartmentId"], "A-01", "Alex Owner", "alex@example.com", "9876543210", "ADMIN", "local-admin"
    )


def test_create_apartment_rejects_duplicate_name(monkeypatch):
    monkeypatch.setattr(repository, "_resource", lambda: object())
    monkeypatch.setattr(repository, "list_apartments", lambda: [{"name": "Cedar Court"}])
    with pytest.raises(ValueError, match="already exists"):
        repository.create_apartment("cedar court", "A-01", "Alex", "alex@example.com", "9876543210")


def make_expense_resource(flat_count=2):
    flats = [
        {"apartmentId": "1", "flatId": f"flat-{number}", "flatNumber": str(number),
         "ownerId": f"owner-{number}", "ownerName": f"Owner {number}", "status": "ACTIVE"}
        for number in range(1, flat_count + 1)
    ]
    return FakeResource({
        "apm-local-Apartments": ExpenseTable([{"apartmentId": "1", "status": "ACTIVE"}], "apartmentId"),
        "apm-local-Flats": ExpenseTable(flats, "flatId"),
        "apm-local-Expenses": ExpenseTable(key_name="expenseKey"),
        "apm-local-MaintenanceCharges": ExpenseTable(key_name="chargeKey"),
    })


def test_owner_expense_creates_rounded_month_charges(monkeypatch):
    resource = make_expense_resource(2)
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    result = repository.create_expense("1", "Security", "2026-04-01", 91, "OWNER_FUNDED")

    charges = resource.tables["apm-local-MaintenanceCharges"].items
    assert len(charges) == 2
    assert {charge["maintenanceCharge"] for charge in charges.values()} == {46}
    assert {charge["paymentStatus"] for charge in charges.values()} == {"PENDING"}
    assert result["allocation"] == {
        "ownerFundedExpenseTotal": 91, "perFlatShare": 46, "flatCount": 2, "totalAllocated": 92,
    }


def test_expense_recalculation_replaces_existing_flat_month_charge(monkeypatch):
    old_charge = {
        "apartmentId": "1", "chargeKey": "2026-04#flat-1", "chargePeriod": "2026-04",
        "flatId": "flat-1", "flatNumber": "1", "ownerId": "owner-1", "ownerName": "Owner 1",
        "maintenanceCharge": 960, "amountReceived": 0, "due": 960, "paymentStatus": "PENDING",
        "remarks": "", "createdAt": "2026-04-01T00:00:00+00:00",
    }
    resource = make_expense_resource(2)
    resource.tables["apm-local-MaintenanceCharges"] = ExpenseTable([old_charge], "chargeKey")
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    repository.create_expense("1", "Security", "2026-04-01", 91, "OWNER_FUNDED")

    charges = resource.tables["apm-local-MaintenanceCharges"].items
    assert len(charges) == 2
    assert charges["2026-04#flat-1"]["maintenanceCharge"] == 46
    assert charges["2026-04#flat-1"]["createdAt"] == old_charge["createdAt"]


def test_new_expense_recalculates_charges_and_preserves_received_amount(monkeypatch):
    resource = make_expense_resource(2)
    monkeypatch.setattr(repository, "_resource", lambda: resource)
    repository.create_expense("1", "Security", "2026-04-01", 91, "OWNER_FUNDED")
    charges_table = resource.tables["apm-local-MaintenanceCharges"]
    charge = charges_table.items["2026-04#flat-1"]
    charges_table.put_item({**charge, "amountReceived": 30, "due": 16, "paymentStatus": "PARTIAL", "remarks": "Paid in part"})

    repository.create_expense("1", "Cleaning", "2026-04-20", 9, "OWNER_FUNDED")

    updated = charges_table.items["2026-04#flat-1"]
    assert updated["maintenanceCharge"] == 50
    assert updated["amountReceived"] == 30
    assert updated["due"] == 20
    assert updated["paymentStatus"] == "PARTIAL"
    assert updated["remarks"] == "Paid in part"


def test_corpus_expense_does_not_change_flat_charges(monkeypatch):
    resource = make_expense_resource(2)
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    result = repository.create_expense("1", "Lift repair", "2026-04-01", 900, "CORPUS")

    assert result["allocation"]["totalAllocated"] == 0
    assert resource.tables["apm-local-MaintenanceCharges"].items == {}


def test_create_partial_month_charge_writes_derived_due_and_status(monkeypatch):
    resource = make_resource()
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    item = repository.upsert_month_charge("1", "2026-03", "10", 960, 860, "Payment delay")

    assert item["chargeKey"] == "2026-03#10"
    assert item["due"] == 100
    assert item["paymentStatus"] == "PARTIAL"
    assert item["remarks"] == "Payment delay"
    assert item["lastUpdatedBy"] == "local-admin"
    assert resource.tables["apm-local-MaintenanceCharges"].put_item_value == item


def test_update_keeps_historical_owner_and_creation_metadata(monkeypatch):
    old_charge = {
        "ownerId": "owner-old",
        "ownerName": "Previous Owner",
        "createdAt": "2026-01-01T00:00:00+00:00",
        "createdBy": "admin-old",
    }
    resource = make_resource(existing_charge=old_charge)
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    item = repository.upsert_month_charge("1", "2026-01", "10", 960, 960, None)

    assert item["ownerId"] == "owner-old"
    assert item["ownerName"] == "Previous Owner"
    assert item["createdAt"] == old_charge["createdAt"]
    assert item["createdBy"] == old_charge["createdBy"]
    assert item["paymentStatus"] == "DONE"
    assert item["due"] == 0


def test_cancelled_apartment_rejects_charge_updates(monkeypatch):
    resource = make_resource(apartment_status="CANCELLED")
    monkeypatch.setattr(repository, "_resource", lambda: resource)

    with pytest.raises(ValueError, match="read-only"):
        repository.upsert_month_charge("1", "2026-03", "10", 960, 0, None)

    assert resource.tables["apm-local-MaintenanceCharges"].put_item_value is None


def test_dashboard_separates_current_dues_from_prior_month_dues(monkeypatch):
    monkeypatch.setattr(
        repository,
        "list_month_charges",
        lambda apartment_id, month: [
            {"maintenanceCharge": 960, "amountReceived": 860, "due": 100, "paymentStatus": "PARTIAL", "flatNumber": "101"}
        ],
    )
    monkeypatch.setattr(repository, "list_month_expenses", lambda apartment_id, month: [{"amount": 960}])
    monkeypatch.setattr(
        repository,
        "list_previous_due_charges",
        lambda apartment_id, month: [{"due": 250, "chargePeriod": "2025-12", "flatNumber": "201"}],
    )

    dashboard = repository.get_month_dashboard("1", "2026-01")

    assert dashboard["totals"]["due"] == 100
    assert dashboard["totals"]["pastDue"] == 250
    assert dashboard["totals"]["totalOutstanding"] == 350
    assert dashboard["pastDueCharges"][0]["chargePeriod"] == "2025-12"
