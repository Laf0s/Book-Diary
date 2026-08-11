def test_create_shelf(client, test_user):
    headers = test_user["headers"]

    payload = {"name": "Улюблені", "columns_count": 5}
    response = client.post("/shelves/", json=payload, headers=headers)

    assert response.status_code == 201, f"ПОМИЛКА ВІД СЕРВЕРА: {response.json()}"
    data = response.json()
    assert data["name"] == "Улюблені"
    assert data["columns_count"] == 5
    assert "id" in data


def test_get_all_shelves(client, test_user):
    headers = test_user["headers"]

    client.post("/shelves/", json={"name": "Полиця 1", "columns_count": 5}, headers=headers)
    client.post("/shelves/", json={"name": "Полиця 2", "columns_count": 3}, headers=headers)

    response = client.get("/shelves/", headers=headers)
    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert data[0]["name"] == "Полиця 1"


def test_update_shelf(client, test_user):
    headers = test_user["headers"]

    create_resp = client.post("/shelves/", json={"name": "Стара назва", "columns_count": 5}, headers=headers)
    shelf_id = create_resp.json()["id"]

    update_resp = client.patch(
        f"/shelves/{shelf_id}",
        json={"name": "Нова назва", "columns_count": 10},
        headers=headers
    )
    assert update_resp.status_code == 200

    data = update_resp.json()
    assert data["name"] == "Нова назва"
    assert data["columns_count"] == 10


def test_delete_shelf(client, test_user):
    headers = test_user["headers"]

    create_resp = client.post("/shelves/", json={"name": "На видалення", "columns_count": 5}, headers=headers)
    shelf_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/shelves/{shelf_id}", headers=headers)
    assert delete_resp.status_code == 204

    get_resp = client.get("/shelves/", headers=headers)
    assert len(get_resp.json()) == 0