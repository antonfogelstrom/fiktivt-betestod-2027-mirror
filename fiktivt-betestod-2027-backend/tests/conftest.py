"""Shared fixtures: the fixed test data set (plan/spec/09-api.md 6.7) and an API client on it.

TestClient(app) without `with` does not run the lifespan, so the API tests override
get_store with a store built from tests/fixtures/minimal/ (spec 6.2, "Pitfall").
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage.csv_files import read_dataset
from app.store import Store, get_store

MINIMAL = Path(__file__).parent / "fixtures" / "minimal"


@pytest.fixture(scope="session")
def minimal_store() -> Store:
    return Store.berakna(read_dataset(MINIMAL))


@pytest.fixture
def client(minimal_store):
    app.dependency_overrides[get_store] = lambda: minimal_store
    yield TestClient(app)
    app.dependency_overrides.pop(get_store, None)
