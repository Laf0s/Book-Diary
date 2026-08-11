from unittest.mock import patch


def test_search_validation(client, test_user):
    headers = test_user["headers"]

    response = client.get("/search/?query=a", headers=headers)
    assert response.status_code == 422, "Має бути помилка валідації для закороткого запиту"


@patch("routers.search_router.KsdBooksService.search_book")
def test_search_external_fallback(mock_ksd_search, client, test_user):
    headers = test_user["headers"]

    mock_ksd_search.return_value = [
        {"title": "Таємна книга з КСД", "authors": "Таємний Автор", "page_count": 300, "google_id": "test_id_1"}
    ]

    response = client.get("/search/?query=Таємна", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Таємна книга з КСД"

    mock_ksd_search.assert_called_once()


@patch("routers.search_router.KsdBooksService.search_book")
def test_search_force_external(mock_ksd_search, client, test_user):
    headers = test_user["headers"]

    mock_ksd_search.return_value = [
        {"title": "Новинка примусово", "authors": "Новий Автор", "page_count": 250, "google_id": "test_id_2"}
    ]

    response = client.get("/search/?query=Новинка&force_external=true", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["title"] == "Новинка примусово"
    mock_ksd_search.assert_called_once()


@patch("routers.search_router.KsdBooksService.search_book")
def test_search_caching_logic(mock_ksd_search, client, test_user):
    headers = test_user["headers"]

    mock_ksd_search.return_value = [
        {"title": "Книга для кешу", "authors": "Автор Кешу", "page_count": 150, "google_id": "test_id_3"}
    ]

    resp1 = client.get("/search/?query=Кешу", headers=headers)
    assert resp1.status_code == 200
    mock_ksd_search.assert_called_once()

    mock_ksd_search.reset_mock()

    resp2 = client.get("/search/?query=Кешу", headers=headers)
    assert resp2.status_code == 200

    data = resp2.json()
    assert len(data) >= 1
    assert data[0]["title"] == "Книга для кешу"

    mock_ksd_search.assert_not_called()