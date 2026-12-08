import pytest
from fastapi.testclient import TestClient

from smart_parking_api.config import settings


def test_health_check(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_parking_entry_status_and_exit_flow(client: TestClient) -> None:
    entry = client.post("/parking/entry", json={"plate_number": "b-123-abc"})
    assert entry.status_code == 201
    data = entry.json()
    assert data["plate_number"] == "B123ABC"
    assert data["is_whitelisted"] is False
    assert data["exit_time"] is None

    # A doua intrare cu aceeași mașină trebuie respinsă (409)
    duplicate = client.post("/parking/entry", json={"plate_number": "B 123 ABC"})
    assert duplicate.status_code == 409

    status_resp = client.get("/parking/status")
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["occupied_spots"] == 1
    assert status_data["available_spots"] == settings.total_spots - 1
    assert status_data["active_plates"] == ["B123ABC"]

    exit_resp = client.post("/parking/exit", json={"plate_number": "B123ABC"})
    assert exit_resp.status_code == 200
    exit_data = exit_resp.json()
    assert exit_data["exit_time"] is not None
    assert exit_data["fee_ron"] == 0.0

    # Ieșirea repetată trebuie să dea 404
    missing_exit = client.post("/parking/exit", json={"plate_number": "B123ABC"})
    assert missing_exit.status_code == 404


def test_whitelist_lifecycle_and_entry_flag(client: TestClient) -> None:
    create = client.post(
        "/whitelist",
        json={"plate_number": "CJ 01 XYZ", "owner_name": "Ana Ionescu"},
    )
    assert create.status_code == 201
    assert create.json()["plate_number"] == "CJ01XYZ"

    duplicate = client.post(
        "/whitelist",
        json={"plate_number": "cj-01-xyz", "owner_name": "Ana Ionescu"},
    )
    assert duplicate.status_code == 409

    entry = client.post("/parking/entry", json={"plate_number": "CJ 01 XYZ"})
    assert entry.status_code == 201
    assert entry.json()["is_whitelisted"] is True

    delete_resp = client.delete("/whitelist/cj-01-xyz")
    assert delete_resp.status_code == 204

    delete_again = client.delete("/whitelist/CJ01XYZ")
    assert delete_again.status_code == 404


def test_parking_full_rejects_new_entry(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "total_spots", 1)

    first = client.post("/parking/entry", json={"plate_number": "B 10 AAA"})
    assert first.status_code == 201

    second = client.post("/parking/entry", json={"plate_number": "B 20 BBB"})
    assert second.status_code == 409
    assert "plină" in second.json()["detail"]
