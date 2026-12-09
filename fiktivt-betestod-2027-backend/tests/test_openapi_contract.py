"""Contract test: the FastAPI app must match the hand-written OpenAPI spec (spec first).

Every operation, called with the examples in the spec against the fixed test data set
(plan/spec/09-api.md 6.7), must return 200 and exactly its 200 example.
"""

from pathlib import Path

import pytest
import yaml

from app.main import app

SPEC_PATH = Path(__file__).resolve().parents[2] / "fiktivt-betestod-2027-openapi" / "openapi.yaml"
HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}

spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))

# The error responses each operation must declare (spec 6.3).
ERRORS = {
    ("/berakna", "post"): {"422"},
    ("/beslut", "get"): {"422"},
    ("/ansokan/{ansokan_id}", "get"): {"404"},
}


def _operations(paths: dict) -> set[tuple[str, str]]:
    return {
        (path, method)
        for path, item in paths.items()
        for method in item
        if method in HTTP_METHODS
    }


OPERATIONS = sorted(_operations(spec["paths"]))


def test_app_routes_match_spec():
    assert _operations(app.openapi()["paths"]) == _operations(spec["paths"])


@pytest.mark.parametrize("path, method", OPERATIONS)
def test_response_matches_spec_example(client, path, method):
    operation = spec["paths"][path][method]
    url, params = path, {}
    for parameter in operation.get("parameters", []):
        if parameter["in"] == "path":
            url = url.replace("{" + parameter["name"] + "}", str(parameter["example"]))
        elif parameter["in"] == "query" and "example" in parameter:
            params[parameter["name"]] = parameter["example"]
    body = operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("example")
    expected = operation["responses"]["200"]["content"]["application/json"]["example"]

    response = client.request(method.upper(), url, params=params, json=body)

    assert response.status_code == 200, response.text
    assert response.json() == expected


@pytest.mark.parametrize("path, method", OPERATIONS)
def test_every_operation_has_a_200_example(path, method):
    assert "example" in spec["paths"][path][method]["responses"]["200"]["content"]["application/json"]


@pytest.mark.parametrize(("operation", "codes"), ERRORS.items())
def test_error_responses_are_declared(operation, codes):
    path, method = operation
    assert codes <= set(spec["paths"][path][method]["responses"])
