from unittest.mock import patch


def test_search_validation(client, test_user):
    headers = test_user["headers"]

    response = client.get("/search/?query=a", headers=headers)
    assert response.status_code == 422, "Має бути помилка валідації для закороткого запиту"


@patch("routers.search_router.KsdBooksService.search_book")
def test_search_external_fallback(mock_ksd_search, client, test_user):
    headers = test_user["headers"]

    mock_ksd_search.return_value = [
        {
            "id": "test_id_1",
            "title": "Таємна книга з КСД",
            "authors": "Новий Автор",
            "page_count": 250,
            "google_id": "test_id_2",
            "format": "paperback",
        }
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
        {
            "id": "test_id_2",
            "title": "Новинка примусово",
            "authors": "Новий Автор",
            "page_count": 250,
            "google_id": "test_id_2",
            "format": "paperback",
        }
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
        {
            "id": "test_id_3",
            "title": "Книга для кешу",
            "authors": "Автор Кешу",
            "page_count": 150,
            "google_id": "test_id_3",
            "format": "paperback",
        }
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


@patch("routers.search_router.KsdBooksService.search_book", side_effect=RuntimeError("КСД недоступний"))
def test_search_external_error_falls_back_to_local(mock_ksd_search, client, test_user):
    response = client.get("/search/?query=Немає", headers=test_user["headers"])

    assert response.status_code == 200
    assert response.json() == []
    mock_ksd_search.assert_called_once()


@patch("routers.search_router.KsdBooksService.search_book", side_effect=RuntimeError("КСД недоступний"))
def test_search_force_external_error_returns_503(mock_ksd_search, client, test_user):
    response = client.get(
        "/search/?query=Немає&force_external=true",
        headers=test_user["headers"],
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Зовнішній сервіс пошуку тимчасово недоступний"
    mock_ksd_search.assert_called_once()


@patch("routers.search_router.GlobalCatalogRepository.save_to_cache", return_value=False)
@patch("routers.search_router.KsdBooksService.search_book", return_value=[{"id": "broken"}])
def test_search_cache_save_error_returns_500(mock_ksd_search, mock_save, client, test_user):
    response = client.get(
        "/search/?query=Нова&force_external=true",
        headers=test_user["headers"],
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Не вдалося зберегти результат пошуку в кеш"
    mock_save.assert_called_once()


@patch("routers.search_router.GlobalCatalogRepository.get_from_cache_by_id", return_value=None)
@patch("routers.search_router.KsdBooksService.search_book", return_value=[{"id": "missing"}])
def test_search_cache_read_error_returns_500(mock_ksd_search, mock_get, client, test_user):
    response = client.get(
        "/search/?query=Нова&force_external=true",
        headers=test_user["headers"],
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Збережену книгу не вдалося отримати з кешу"
    mock_get.assert_called_once_with("missing")