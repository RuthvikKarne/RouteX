from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "RouteX"
    assert "version" in payload
    assert "timestamp" in payload


def test_openapi_docs_available() -> None:
    response = client.get("/docs")
    assert response.status_code == 200
