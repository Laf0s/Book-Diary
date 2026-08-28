from datetime import datetime


def test_create_annotation(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Алгоритми", "authors": "Кормен"}, headers=headers)
    assert book_resp.status_code == 201
    book_id = book_resp.json()["id"]

    payload = {
        "book_id": book_id,
        "reached_page": 42,
        "timestamp": datetime.now().isoformat(),
        "entry_type": "note",
        "text": "Прочитав про сортування"
    }

    response = client.post("/annotations/", json=payload, headers=headers)
    assert response.status_code == 201, f"Помилка від сервера: {response.json()}"

    data = response.json()
    assert data["reached_page"] == 42
    assert data["text"] == "Прочитав про сортування"
    assert data["entry_type"] == "note"
    assert "id" in data


def test_get_book_annotations(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Структури даних"}, headers=headers)
    book_id = book_resp.json()["id"]

    client.post("/annotations/", json={
        "book_id": book_id,
        "reached_page": 10,
        "entry_type": "note",
        "text": "test note"
    }, headers=headers)

    client.post("/annotations/", json={
        "book_id": book_id,
        "reached_page": 15,
        "entry_type": "note",
        "text": "Важлива думка"
    }, headers=headers)

    client.post("/annotations/", json={
        "book_id": book_id,
        "reached_page": 20,
        "entry_type": "quote",
        "text": "Важлива цитата"
    }, headers=headers)

    response = client.get(f"/annotations/book/{book_id}", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 3


def test_update_annotation(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Книга для оновлення нотаток"}, headers=headers)
    book_id = book_resp.json()["id"]

    prog_resp = client.post("/annotations/", json={
        "book_id": book_id,
        "reached_page": 100,
        "entry_type": "quote",
        "text" : "Велика цитата"
    }, headers=headers)
    prog_id = prog_resp.json()["id"]

    update_resp = client.patch(
        f"/annotations/{prog_id}",
        json={"text": "Виправив помилку", "entry_type": "note"},
        headers=headers
    )
    assert update_resp.status_code == 200, f"Помилка: {update_resp.json()}"

    data = update_resp.json()
    assert data["text"] == "Виправив помилку"
    assert data["entry_type"] == "note"


def test_delete_annotation(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Книга для видалення анотацій"}, headers=headers)
    book_id = book_resp.json()["id"]

    prog_resp = client.post("/annotations/", json={
        "book_id": book_id,
        "reached_page": 150,
        "timestamp": "2026-08-11T14:00:00",
        "entry_type": "note",
        "text": "test note"
    }, headers=headers)
    prog_id = prog_resp.json()["id"]

    delete_resp = client.delete(f"/annotations/{prog_id}", headers=headers)
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/annotations/book/{book_id}", headers=headers)
    assert get_resp.status_code == 200
    assert not any(entry["id"] == prog_id for entry in get_resp.json()), "Запис прогресу досі існує!"