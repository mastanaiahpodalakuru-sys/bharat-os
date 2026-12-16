"""Unit and API tests for Bharat Search Phase 1 FastAPI backend."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.app import app, storage  # noqa: E402


client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_providers_disclosure_and_categories() -> None:
    resp = client.get("/api/v1/providers")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["categories"]) == 10
    keys = {p["key"] for p in data["providers"]}
    assert {"brave_api", "google_cse", "curated_india_directory"}.issubset(keys)


def test_search_and_opt_out_history(tmp_path: Path) -> None:
    storage.sqlite_path = tmp_path / "test.db"
    storage._init_sqlite()

    # Disable history first
    pref = client.put(
        "/api/v1/preferences",
        json={
            "profile_id": "test-user",
            "language_code": "te-IN",
            "region_code": "IN",
            "safe_search": "strict",
            "history_enabled": False,
            "default_provider": "curated_india_directory",
        },
    )
    assert pref.status_code == 200
    assert pref.json()["history_enabled"] is False

    res = client.get("/api/v1/search?q=DigiLocker&category=government&profile_id=test-user")
    assert res.status_code == 200
    body = res.json()
    assert "Curated" in body["provider_used"]
    assert any("digilocker.gov.in" in item["url"] for item in body["results"])

    hist = client.get("/api/v1/history?profile_id=test-user")
    assert hist.status_code == 200
    assert hist.json()["history"] == []


def test_invalid_category_rejected() -> None:
    resp = client.get("/api/v1/search?q=india&category=invalid_cat")
    assert resp.status_code == 400
