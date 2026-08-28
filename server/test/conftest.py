import os
import pytest
from fastapi.testclient import TestClient
import uuid
from pathlib import Path

from server.core.config import settings

settings.db_path = Path(__file__).resolve().parent / "test.db"

from server.main_server import app
from server.db.connection import DatabaseCore
from server.db.migrations import DatabaseInitializer


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    core = DatabaseInitializer()
    core.init_master_db(DatabaseCore(str(settings.db_path)))
    yield

    if os.path.exists(settings.db_path):
       os.remove(settings.db_path)


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="function")
def test_user(client):
    unique_name = f"user_{uuid.uuid4().hex[:6]}"
    response = client.post(
        "/auth/register",
        json={"username": unique_name, "password": "test_password"}
    )
    assert response.status_code == 201, f"Помилка створення юзера: {response.text}"

    user_id = response.json()["id"]
    return {"id": user_id, "headers": {"User-Id": user_id}}