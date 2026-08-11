from datetime import datetime


def test_create_progress(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Алгоритми", "authors": "Кормен"}, headers=headers)
    assert book_resp.status_code == 201
    book_id = book_resp.json()["id"]

    payload = {
        "book_id": book_id,
        "reached_page": 42,
        "timestamp": datetime.now().isoformat(),
        "entry_type": "progress",
        "notes": "Прочитав про сортування"
    }

    response = client.post("/progress/", json=payload, headers=headers)
    assert response.status_code == 201, f"Помилка від сервера: {response.json()}"

    data = response.json()
    assert data["reached_page"] == 42
    assert data["notes"] == "Прочитав про сортування"
    assert data["entry_type"] == "progress"
    assert "id" in data


def test_get_book_progress(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Структури даних"}, headers=headers)
    book_id = book_resp.json()["id"]

    client.post("/progress/", json={
        "book_id": book_id,
        "reached_page": 10,
        "timestamp": "2026-08-11T12:00:00",
        "entry_type": "progress"
    }, headers=headers)

    client.post("/progress/", json={
        "book_id": book_id,
        "reached_page": 15,
        "timestamp": "2026-08-12T12:00:00",
        "entry_type": "note",
        "notes": "Важлива думка"
    }, headers=headers)

    client.post("/progress/", json={
        "book_id": book_id,
        "reached_page": 20,
        "timestamp": "2026-08-11T12:00:00",
        "entry_type": "quote",
        "notes": "Важлива цитата"
    }, headers=headers)

    response = client.get(f"/progress/book/{book_id}", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2


def test_update_progress(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Книга для оновлення нотаток"}, headers=headers)
    book_id = book_resp.json()["id"]

    prog_resp = client.post("/progress/", json={
        "book_id": book_id,
        "reached_page": 100,
        "timestamp": "2026-08-11T10:00:00",
        "entry_type": "quote",
        "notes" : "Велика цитата"
    }, headers=headers)
    prog_id = prog_resp.json()["id"]

    update_resp = client.patch(
        f"/progress/{prog_id}",
        json={"notes": "Виправив помилку", "entry_type": "note"},
        headers=headers
    )
    assert update_resp.status_code == 200, f"Помилка: {update_resp.json()}"

    data = update_resp.json()
    assert data["notes"] == "Виправив помилку"
    assert data["entry_type"] == "note"


def test_delete_progress(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Книга для видалення прогресу"}, headers=headers)
    book_id = book_resp.json()["id"]

    prog_resp = client.post("/progress/", json={
        "book_id": book_id,
        "reached_page": 150,
        "timestamp": "2026-08-11T14:00:00"
    }, headers=headers)
    prog_id = prog_resp.json()["id"]

    delete_resp = client.delete(f"/progress/{prog_id}", headers=headers)
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/progress/book/{book_id}", headers=headers)
    assert get_resp.status_code == 200
    assert not any(entry["id"] == prog_id for entry in get_resp.json()), "Запис прогресу досі існує!"