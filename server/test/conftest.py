import os
import pytest
from fastapi.testclient import TestClient
import uuid

from core.config import settings
settings.DB_NAME = "test.db"

from main_server import app
from db.repository import DatabaseCore, DatabaseInitializer


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    core = DatabaseInitializer()
    core.init_master_db(DatabaseCore(settings.DB_NAME))
    yield

    if os.path.exists(settings.DB_NAME):
       os.remove(settings.DB_NAME)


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