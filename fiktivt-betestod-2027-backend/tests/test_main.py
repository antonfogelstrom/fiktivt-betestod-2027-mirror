"""Smoke tests for the infrastructure check: health, hello and CORS."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_hello_returns_greeting():
    response = client.get("/hello")

    assert response.status_code == 200
    assert response.json() == {"message": "hello betestod"}


def _preflight(origin: str):
    return client.options(
        "/hello",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )


def test_cors_allows_local_expo_web():
    response = _preflight("http://localhost:8081")

    assert response.headers.get("access-control-allow-origin") == "http://localhost:8081"


def test_cors_rejects_unknown_origin():
    response = _preflight("https://evil.example")

    assert "access-control-allow-origin" not in response.headers
