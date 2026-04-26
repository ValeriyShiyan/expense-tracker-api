from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app


def test_health_check(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPENSE_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_category_and_prevent_duplicate(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPENSE_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        response = client.post("/categories", json={"name": "Food"})
        duplicate = client.post("/categories", json={"name": "Food"})
        categories = client.get("/categories")

    assert response.status_code == 201
    assert response.json()["name"] == "Food"
    assert duplicate.status_code == 409
    assert categories.status_code == 200
    assert categories.json() == [{"id": 1, "name": "Food"}]


def test_create_and_filter_transactions(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPENSE_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        category = client.post("/categories", json={"name": "Transport"}).json()
        created = client.post(
            "/transactions",
            json={
                "type": "expense",
                "amount": "350.00",
                "category_id": category["id"],
                "description": "Taxi",
                "date": "2026-04-25",
            },
        )
        filtered = client.get("/transactions", params={"type": "expense", "category_id": category["id"]})

    assert created.status_code == 201
    created_body = created.json()
    assert created_body["amount"] == "350.00"
    assert created_body["category_name"] == "Transport"

    assert filtered.status_code == 200
    assert len(filtered.json()) == 1
    assert filtered.json()[0]["description"] == "Taxi"


def test_monthly_statistics(tmp_path, monkeypatch):
    monkeypatch.setenv("EXPENSE_TRACKER_DB", str(tmp_path / "test.db"))
    with TestClient(app) as client:
        food = client.post("/categories", json={"name": "Food"}).json()
        client.post(
            "/transactions",
            json={
                "type": "income",
                "amount": "100000.00",
                "description": "Salary",
                "date": "2026-04-01",
            },
        )
        client.post(
            "/transactions",
            json={
                "type": "expense",
                "amount": "1234.50",
                "category_id": food["id"],
                "description": "Groceries",
                "date": "2026-04-02",
            },
        )
        stats = client.get("/statistics/monthly", params={"year": 2026, "month": 4})

    assert stats.status_code == 200
    stats_body = stats.json()
    assert stats_body["income"] == "100000.00"
    assert stats_body["expense"] == "1234.50"
    assert stats_body["balance"] == "98765.50"
    assert stats_body["expenses_by_category"] == [{"category_name": "Food", "total": "1234.50"}]
