from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_budget_flow(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    client.post("/transactions", json={"kind": "income", "amount": 1000, "category": "salary"})
    r = client.post("/transactions", json={"kind": "expense", "amount": 250.50, "category": "food"})
    assert r.status_code == 201
    assert client.get("/summary").json()["balance"] == 749.5
    assert client.delete(f"/transactions/{r.json()['id']}").status_code == 204
    assert client.delete("/transactions/999").status_code == 404


def test_rejects_negative_amount():
    r = client.post("/transactions", json={"kind": "expense", "amount": -5, "category": "x"})
    assert r.status_code == 422


def test_home_page():
    r = client.get("/")
    assert r.status_code == 200
    assert "Budget Tracker" in r.text
