"""Shared pytest fixtures for API and service tests."""

import io
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

# Configure isolated test environment before importing app modules
os.environ["APP_ENV"] = "test"
os.environ["MOCK_ML_INFERENCE"] = "true"
os.environ["ENABLE_LPR"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-pytest-only-32chars"

from app.core.config import get_settings
from app.core.database import Base, engine
from app.main import create_app


@pytest.fixture(autouse=True)
def reset_database(tmp_path: Path):
    """Recreate all tables before each test for deterministic isolation."""
    get_settings.cache_clear()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client() -> TestClient:
    app = create_app()
    with TestClient(app) as c:
        yield c


def make_test_jpeg_bytes(width: int = 120, height: int = 80) -> bytes:
    """Generate a valid in-memory JPEG image without external files."""
    img = Image.new("RGB", (width, height), color=(40, 120, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def signup_and_login(
    client: TestClient,
    username: str,
    email: str,
    password: str = "Passw0rd123",
) -> str:
    res = client.post(
        "/api/v1/auth/signup",
        json={"username": username, "email": email, "password": password},
    )
    assert res.status_code == 201, res.text
    login_res = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    return login_res.json()["access_token"]
