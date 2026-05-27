import time

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _token(username: str = "admin") -> str:
    r = client.post(
        "/auth/login",
        data={"username": username, "password": "password"},
    )
    assert r.status_code == 200
    return r.json()["access_token"]


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_login_and_me():
    token = _token("admin")
    r = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["username"] == "admin"
    assert r.json()["role"] == "admin"


def test_avls_positions():
    token = _token("control")
    r = client.get("/avls/positions", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_driver_panic_creates_incident():
    token = _token("driver1")
    before = client.get("/incidents", headers={"Authorization": f"Bearer {token}"})
    assert before.status_code == 200
    count_before = len(before.json())

    r = client.post("/incidents/panic", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    body = r.json()
    assert body["severity"] == "P1"
    assert body["type"] == "breakdown"

    after = client.get("/incidents", headers={"Authorization": f"Bearer {token}"})
    assert len(after.json()) >= count_before


def test_driver_panic_rate_limited():
    token = _token("driver1")
    first = client.post("/incidents/panic", headers={"Authorization": f"Bearer {token}"})
    if first.status_code == 429:
        time.sleep(31)
        first = client.post("/incidents/panic", headers={"Authorization": f"Bearer {token}"})
    assert first.status_code == 200

    second = client.post("/incidents/panic", headers={"Authorization": f"Bearer {token}"})
    assert second.status_code == 429
    assert "Please wait" in second.json()["detail"]


def test_roster_endpoint():
    token = _token("manager_noida")
    r = client.get("/scheduling/roster", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    data = r.json()
    assert "drivers" in data
    assert "cells" in data
    assert len(data["days"]) == 7
