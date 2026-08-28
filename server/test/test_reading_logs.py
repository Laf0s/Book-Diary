from datetime import datetime


def test_create_log(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Алгоритми", "authors": "Кормен"}, headers=headers)
    assert book_resp.status_code == 201
    book_id = book_resp.json()["id"]

    payload = {
        "book_id": book_id,
        "reached_page": 42,
        "timestamp": datetime.now().isoformat(),
    }

    response = client.post("/reading-logs/", json=payload, headers=headers)
    assert response.status_code == 201, f"Помилка від сервера: {response.json()}"

    data = response.json()
    assert data["reached_page"] == 42
    assert "id" in data


def test_get_book_logs(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Структури даних"}, headers=headers)
    book_id = book_resp.json()["id"]

    client.post("/reading-logs/", json={
        "book_id": book_id,
        "reached_page": 10,
        "timestamp": datetime.now().isoformat()
    }, headers=headers)

    client.post("/reading-logs/", json={
        "book_id": book_id,
        "reached_page": 15,
        "timestamp": datetime.now().isoformat()
    }, headers=headers)

    client.post("/reading-logs/", json={
        "book_id": book_id,
        "reached_page": 20,
        "timestamp": datetime.now().isoformat()
    }, headers=headers)

    response = client.get(f"/reading-logs/book/{book_id}", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 3