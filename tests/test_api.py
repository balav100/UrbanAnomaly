import pytest
from fastapi.testclient import TestClient

from urban import main


@pytest.fixture
def client():
    main.clients.clear()
    return TestClient(main.app)


def test_sample_and_primary_api(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
    assert client.get("/api/sample.csv").content.startswith(b"timestamp,station,")
    response = client.get("/api/sample")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert response.json()["alert_count"] > 0
    upload = client.post("/api/analyze", headers={"Content-Type": "text/csv"}, content=main.SAMPLE.read_bytes())
    assert upload.json() == response.json()


def test_upload_and_parameter_errors(client):
    assert client.get("/api/sample?sensitivity=nan").status_code == 422
    assert client.post("/api/analyze", json={}).status_code == 415
    assert client.post("/api/analyze", headers={"Content-Type": "text/csv"}, content=b"x" * 2_000_001).status_code == 413
    assert client.post("/api/analyze", headers={"Content-Type": "text/csv"}, content=b"").status_code == 422


def test_rate_limit(client, monkeypatch):
    monkeypatch.setattr(main, "RATE", 1)
    assert client.get("/api/sample").status_code == 200
    assert client.get("/api/sample").status_code == 429


def test_busy_capacity(client):
    assert main.slot.acquire(blocking=False)
    try:
        assert client.get("/api/sample").status_code == 503
    finally:
        main.slot.release()
