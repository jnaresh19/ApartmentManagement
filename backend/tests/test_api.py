import asyncio

from httpx import ASGITransport, AsyncClient

from backend.app.main import app
from backend.app import main


def request(method, path, json=None):
    async def send():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, json=json)

    return asyncio.run(send())


def test_health_endpoint():
    response = request("GET", "/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_apartments_endpoint_returns_directory(monkeypatch):
    monkeypatch.setattr(main, "list_apartments", lambda: [
        {"apartmentId": "1", "name": "North Court", "status": "ACTIVE"},
        {"apartmentId": "2", "name": "Lake View", "status": "ACTIVE"},
    ])
    response = request("GET", "/api/apartments")
    assert response.status_code == 200
    assert [item["apartmentId"] for item in response.json()] == ["1", "2"]


def test_create_apartment_passes_trimmed_details_and_owner_contact(monkeypatch):
    created = {}

    def fake_create(*args):
        created["args"] = args
        return {"apartment": {"apartmentId": "new-id", "name": args[0]}, "firstFlat": {"role": "ADMIN"}}

    monkeypatch.setattr(main, "create_apartment", fake_create)
    response = request("POST", "/api/apartments", json={
        "name": "  Cedar Court ", "flatNumber": " A-01 ", "ownerName": " Alex Owner ",
        "email": " ALEX@example.com ", "phone": " 9876543210 ",
    })
    assert response.status_code == 200
    assert created["args"] == ("Cedar Court", "A-01", "Alex Owner", "alex@example.com", "9876543210")
    assert response.json()["firstFlat"]["role"] == "ADMIN"


def test_create_apartment_rejects_invalid_email():
    response = request("POST", "/api/apartments", json={
        "name": "Cedar Court", "flatNumber": "A-01", "ownerName": "Alex Owner",
        "email": "not-an-email", "phone": "9876543210",
    })
    assert response.status_code == 422


def test_dashboard_returns_month_summary(monkeypatch):
    def fake_dashboard(apartment_id, month):
        assert apartment_id == "1"
        assert month == "2026-01"
        return {"apartmentId": apartment_id, "month": month, "totals": {"due": 100}}

    monkeypatch.setattr(main, "get_month_dashboard", fake_dashboard)
    response = request("GET", "/api/apartments/1/dashboard?month=2026-01")
    assert response.status_code == 200
    assert response.json()["totals"]["due"] == 100


def test_dashboard_rejects_invalid_month():
    response = request("GET", "/api/apartments/1/dashboard?month=2026-13")
    assert response.status_code == 422


def test_add_owner_funded_expense_forwards_date_amount_and_source(monkeypatch):
    saved = {}

    def fake_create(**kwargs):
        saved.update(kwargs)
        return {"expense": {"category": kwargs["category"]}, "allocation": {"perFlatShare": 50}}

    monkeypatch.setattr(main, "create_expense", fake_create)
    response = request("POST", "/api/apartments/1/expenses", json={
        "category": "  Security ", "expenseDate": "2026-04-15", "amount": 100,
        "fundingSource": "OWNER_FUNDED", "notes": "April security bill",
    })
    assert response.status_code == 200
    assert saved == {
        "apartment_id": "1", "category": "Security", "expense_date": "2026-04-15",
        "amount": 100, "funding_source": "OWNER_FUNDED", "notes": "April security bill",
    }


def test_recalculate_month_charges_validates_month_and_returns_result(monkeypatch):
    monkeypatch.setattr(main, "recalculate_month_charges", lambda apartment_id, month: {
        "ownerFundedExpenseTotal": 100, "perFlatShare": 50, "flatCount": 2, "totalAllocated": 100,
    })
    response = request("POST", "/api/apartments/1/expenses/recalculate/2026-04")
    assert response.status_code == 200
    assert response.json()["perFlatShare"] == 50

    invalid = request("POST", "/api/apartments/1/expenses/recalculate/2026-13")
    assert invalid.status_code == 422


def test_expense_rejects_zero_amount_and_invalid_source():
    response = request("POST", "/api/apartments/1/expenses", json={
        "category": "Security", "expenseDate": "2026-04-15", "amount": 0,
        "fundingSource": "UNKNOWN",
    })
    assert response.status_code == 422


def test_partial_payment_requires_remarks_before_storage(monkeypatch):
    def should_not_write(**kwargs):
        raise AssertionError("invalid partial payment reached storage")

    monkeypatch.setattr(main, "upsert_month_charge", should_not_write)
    response = request(
        "PUT",
        "/api/apartments/1/charges/2026-01/1",
        json={"maintenanceCharge": 960, "amountReceived": 860},
    )
    assert response.status_code == 422
    assert "Remarks are required" in response.json()["detail"]


def test_valid_partial_payment_reaches_storage(monkeypatch):
    saved = {}

    def fake_upsert(**kwargs):
        saved.update(kwargs)
        return {"paymentStatus": "PARTIAL", "due": 100}

    monkeypatch.setattr(main, "upsert_month_charge", fake_upsert)
    response = request(
        "PUT",
        "/api/apartments/1/charges/2026-01/1",
        json={"maintenanceCharge": 960, "amountReceived": 860, "remarks": "Owner issue"},
    )
    assert response.status_code == 200
    assert response.json() == {"paymentStatus": "PARTIAL", "due": 100}
    assert saved["remarks"] == "Owner issue"


def test_charge_update_rejects_overpayment():
    response = request(
        "PUT",
        "/api/apartments/1/charges/2026-01/1",
        json={"maintenanceCharge": 960, "amountReceived": 961},
    )
    assert response.status_code == 422
    assert "cannot exceed" in response.json()["detail"]


def test_add_flat_passes_normalized_owner_profile(monkeypatch):
    saved = {}

    def fake_create(*args):
        saved["args"] = args
        return {"flatNumber": args[1], "ownerName": args[2]}

    monkeypatch.setattr(main, "create_flat", fake_create)
    response = request("POST", "/api/apartments/1/flats", json={
        "flatNumber": "  A-101 ", "ownerName": "  Sam Owner ",
        "email": " SAM@example.com ", "phone": " 1234567890 ", "role": "ADMIN",
    })
    assert response.status_code == 200
    assert saved["args"] == ("1", "A-101", "Sam Owner", "sam@example.com", "1234567890", "ADMIN")


def test_add_flat_rejects_invalid_role():
    response = request("POST", "/api/apartments/1/flats", json={
        "flatNumber": "A-101", "ownerName": "Sam Owner", "email": "sam@example.com",
        "phone": "1234567890", "role": "TREASURER",
    })
    assert response.status_code == 422


def test_flat_update_maps_last_admin_validation(monkeypatch):
    def reject(*args):
        raise ValueError("At least one active apartment admin is required")

    monkeypatch.setattr(main, "update_flat", reject)
    response = request("PUT", "/api/apartments/1/flats/flat-1", json={
        "flatNumber": "A-101", "ownerName": "Sam Owner", "email": "sam@example.com",
        "phone": "1234567890", "role": "OWNER", "status": "ACTIVE",
    })
    assert response.status_code == 422
    assert "active apartment admin" in response.json()["detail"]
