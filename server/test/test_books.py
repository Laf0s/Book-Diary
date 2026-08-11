def test_create_book(client, test_user):
    headers = test_user["headers"]

    payload = {
        "title": "Дюна",
        "authors": "Френк Герберт"
    }

    response = client.post("/books/", json=payload, headers=headers)
    assert response.status_code == 201, f"ПОМИЛКА ВІД СЕРВЕРА: {response.json()}"

    data = response.json()
    assert data["title"] == "Дюна"
    assert data["authors"] == "Френк Герберт"
    assert "id" in data


def test_get_all_books(client, test_user):
    headers = test_user["headers"]

    client.post("/books/", json={"title": "1984", "authors": "Джордж Оруелл"}, headers=headers)
    client.post("/books/", json={"title": "Майстер і Маргарита", "authors": "Булгаков"}, headers=headers)

    response = client.get("/books/", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2


def test_update_book(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Clean Code", "authors": "Robert Martin"}, headers=headers)
    book_id = book_resp.json()["id"]

    update_resp = client.patch(
        f"/books/{book_id}",
        json={"rating": 5},
        headers=headers
    )
    assert update_resp.status_code == 200, f"Помилка: {update_resp.json()}"
    assert update_resp.json()["rating"] == 5


def test_delete_book(client, test_user):
    headers = test_user["headers"]

    book_resp = client.post("/books/", json={"title": "Книга-привид", "authors": "Анонім"}, headers=headers)
    book_id = book_resp.json()["id"]

    delete_resp = client.delete(f"/books/{book_id}", headers=headers)
    assert delete_resp.status_code == 204

    get_resp = client.get("/books/", headers=headers)
    assert get_resp.status_code == 200

    books_list = get_resp.json()
    assert not any(book["id"] == book_id for book in books_list), "Книга досі існує в базі!"


def test_book_positioning_and_fetching(client, test_user):
    headers = test_user["headers"]

    shelf_resp = client.post("/shelves/", json={"name": "Прочитане", "columns_count": 5}, headers=headers)
    assert shelf_resp.status_code == 201
    shelf_id = shelf_resp.json()["id"]

    book_resp = client.post("/books/", json={"title": "Кобзар", "authors": "Тарас Шевченко"}, headers=headers)
    assert book_resp.status_code == 201
    book_id = book_resp.json()["id"]

    pos_payload = {
        "shelf_id": shelf_id,
        "row": 1,
        "col": 1
    }
    pos_resp = client.put(f"/books/{book_id}/position", json=pos_payload, headers=headers)
    assert pos_resp.status_code == 200, f"Помилка позиціонування: {pos_resp.json()}"
    assert pos_resp.json()["status"] == "success"

    get_shelf_books_resp = client.get(f"/books/shelf/{shelf_id}", headers=headers)
    assert get_shelf_books_resp.status_code == 200

    books_on_shelf = get_shelf_books_resp.json()
    assert len(books_on_shelf) == 1
    assert books_on_shelf[0]["id"] == book_id