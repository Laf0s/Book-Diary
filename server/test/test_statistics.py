from datetime import date, datetime, time, timedelta


def timestamp_for(day: date) -> str:
    return datetime.combine(day, time(12)).isoformat()


def test_get_empty_statistics(client, test_user):
    response = client.get("/statistics/user", headers=test_user["headers"])

    assert response.status_code == 200
    data = response.json()
    assert data["total_books_read"] == 0
    assert data["total_pages_read"] == 0
    assert data["total_reading_days"] == 0
    assert data["avg_pages_per_day"] == 0.0
    assert data["current_streak_days"] == 0
    assert data["longest_streak_days"] == 0
    assert data["reading_calendar"] == []
    assert data["books_by_status"] == {}
    assert data["books_by_format"] == {}
    assert data["yearly_goal"] is None
    assert data["monthly_goal"] is None


def test_get_statistics_with_books_and_reading_logs(client, test_user):
    headers = test_user["headers"]
    today = date.today()

    completed_book = client.post(
        "/books/",
        json={"title": "Завершена", "page_count": 100, "format": "paperback"},
        headers=headers,
    ).json()
    reading_book = client.post(
        "/books/",
        json={"title": "Читається", "page_count": 50, "format": "ebook"},
        headers=headers,
    ).json()
    client.post(
        "/books/",
        json={"title": "Запланована", "format": "hardcover"},
        headers=headers,
    )

    completed_log = client.post(
        "/reading-logs/",
        json={
            "book_id": completed_book["id"],
            "reached_page": 100,
            "timestamp": timestamp_for(today),
        },
        headers=headers,
    )
    assert completed_log.status_code == 201

    reading_log = client.post(
        "/reading-logs/",
        json={
            "book_id": reading_book["id"],
            "reached_page": 20,
            "timestamp": timestamp_for(today - timedelta(days=1)),
        },
        headers=headers,
    )
    assert reading_log.status_code == 201

    response = client.get("/statistics/user", headers=headers)

    assert response.status_code == 200
    data = response.json()
    assert data["total_books_read"] == 1
    assert data["total_pages_read"] == 120
    assert data["total_reading_days"] == 2
    assert data["avg_pages_per_day"] == 60.0
    assert data["current_streak_days"] == 2
    assert data["longest_streak_days"] == 2
    assert data["books_by_status"] == {
        "completed": 1,
        "reading": 1,
        "planned": 1,
    }
    assert data["books_by_format"] == {
        "paperback": 1,
        "ebook": 1,
        "hardcover": 1,
    }
    assert len(data["reading_calendar"]) == 2
    assert data["reading_calendar"][0]["pages_read"] == 100
    assert data["reading_calendar"][1]["pages_read"] == 20


def test_statistics_requires_user_id_header(client):
    response = client.get("/statistics/user")

    assert response.status_code == 422
