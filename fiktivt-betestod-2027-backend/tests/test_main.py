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


def _post_preflight(origin: str):
    return client.options(
        "/berakna",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )


def test_cors_allows_the_calculator_post_from_local_expo_web():
    """The calculator sends JSON, so the browser preflights POST with Content-Type (spec 09 6.6)."""
    response = _post_preflight("http://localhost:8081")

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8081"
    assert "POST" in response.headers["access-control-allow-methods"]
    assert "content-type" in response.headers["access-control-allow-headers"].lower()


def test_cors_rejects_a_post_from_an_unknown_origin():
    response = _post_preflight("https://evil.example")

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_cors_does_not_allow_other_methods():
    response = client.options(
        "/berakna",
        headers={"Origin": "http://localhost:8081", "Access-Control-Request-Method": "DELETE"},
    )

    assert response.status_code == 400
