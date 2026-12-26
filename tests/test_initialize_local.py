from data_model import initialize_local


class FakeApartmentsTable:
    def __init__(self, items):
        self.items = items

    def scan(self, **kwargs):
        return {"Items": self.items[: kwargs.get("Limit", len(self.items))]}


class FakeResource:
    def __init__(self, items):
        self.table = FakeApartmentsTable(items)

    def Table(self, name):
        assert name == "apm-local-Apartments"
        return self.table


def test_initialize_local_seeds_only_when_apartment_table_is_empty(monkeypatch):
    seeded = []
    monkeypatch.setattr(initialize_local, "create_tables", lambda: None)
    monkeypatch.setattr(initialize_local, "dynamodb_resource", lambda: FakeResource([]))
    monkeypatch.setattr(initialize_local, "load_sample", lambda: seeded.append(True))

    assert initialize_local.initialize_local() is True
    assert seeded == [True]


def test_initialize_local_preserves_existing_data(monkeypatch):
    seeded = []
    monkeypatch.setattr(initialize_local, "create_tables", lambda: None)
    monkeypatch.setattr(
        initialize_local, "dynamodb_resource",
        lambda: FakeResource([{"apartmentId": "1", "name": "Existing Apartment"}]),
    )
    monkeypatch.setattr(initialize_local, "load_sample", lambda: seeded.append(True))

    assert initialize_local.initialize_local() is False
    assert seeded == []
