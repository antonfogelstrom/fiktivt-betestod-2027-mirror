"""Contract test: the FastAPI app must match the hand-written OpenAPI spec (spec first)."""

from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from app.main import app

SPEC_PATH = Path(__file__).resolve().parents[2] / "fiktivt-betestod-2027-openapi" / "openapi.yaml"
HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}

spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
client = TestClient(app)


def _operations(paths: dict) -> set[tuple[str, str]]:
    return {
        (path, method)
        for path, item in paths.items()
        for method in item
        if method in HTTP_METHODS
    }


def test_app_routes_match_spec():
    assert _operations(app.openapi()["paths"]) == _operations(spec["paths"])


@pytest.mark.parametrize("path, method", sorted(_operations(spec["paths"])))
def test_response_matches_spec_example(path, method):
    expected = spec["paths"][path][method]["responses"]["200"]["content"]["application/json"]["example"]

    response = client.request(method.upper(), path)

    assert response.status_code == 200
    assert response.json() == expected
