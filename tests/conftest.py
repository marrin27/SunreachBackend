import os

import pytest
from fastapi.testclient import TestClient

# Use disposable settings before importing the app; the test suite must not
# depend on a developer's .env file or connect to a real service.
os.environ.update(
    {
        "MONGO_URI": "mongodb://127.0.0.1:27017",
        "JWT_SECRET_KEY": "test-only-secret-key-not-for-deployment",
        "MINIO_ENDPOINT": "localhost:9000",
        "MINIO_ACCESS_KEY": "test-user",
        "MINIO_SECRET_KEY": "test-only-secret",
        "MINIO_BUCKET": "test-media",
    }
)

from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def clear_dependency_overrides():
    # Isolate route dependencies between tests, including after a failed assertion.
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def client():
    return TestClient(app)
