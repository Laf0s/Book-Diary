import uuid


def test_register_new_user(client):
    unique_username = f"user_{uuid.uuid4().hex[:6]}"
    payload = {"username": unique_username, "password": "secure_password_123"}

    response = client.post("/auth/register", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert "id" in data
    assert data["username"] == unique_username


def test_login_user(client, test_user):
    unique_username = f"login_user_{uuid.uuid4().hex[:6]}"
    client.post("/auth/register", json={"username": unique_username, "password": "my_password"})

    response = client.post("/auth/login", json={"username": unique_username, "password": "my_password"})
    assert response.status_code == 200
    assert "id" in response.json()


def test_update_user(client, test_user):
    headers = test_user["headers"]
    new_username = f"updated_{uuid.uuid4().hex[:6]}"

    response = client.patch(
        "/auth/user",
        json={"username": new_username},
        headers=headers
    )
    assert response.status_code == 200
    assert response.json()["username"] == new_username


def test_delete_user(client, test_user):
    headers = test_user["headers"]

    response = client.delete("/auth/user", headers=headers)
    assert response.status_code == 204

    patch_response = client.patch("/auth/user", json={"username": "ghost"}, headers=headers)
    assert patch_response.status_code == 404