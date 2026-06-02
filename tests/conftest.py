import pytest
from fastapi.testclient import TestClient

from jobq import store
from jobq.app import app


@pytest.fixture(autouse=True)
def _reset_state():
    store.reset()
    yield
    store.reset()


@pytest.fixture
def client():
    return TestClient(app)
