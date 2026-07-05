import requests
import os
from dotenv import load_dotenv
from constants import GENRE_MAPPING, PUBLISHER_MAPPING

load_dotenv()


class GoogleBooksService:
    BASE_URL = "https://www.googleapis.com/books/v1/volumes"

    def __init__(self):
        self.API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY")

    def search_book(self, query: str, max_results: int = 3) -> list:
        if not self.API_KEY:
            print("Помилка: API ключ не знайдено в .env файлі!")
            return []

        params = {
            "q": query,
            "maxResults": max_results,
            "langRestrict": "uk",
            "key": self.API_KEY
        }

        try:
            response = requests.get(self.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()

            if "items" not in data:
                return []

            results = []
            for item in data["items"]:
                volume_info = item.get("volumeInfo", {})

                categories_list = volume_info.get("categories", ["Невідомий жанр"])
                translated_genres = [GENRE_MAPPING.get(g, g) for g in categories_list]
                genres_str = ", ".join(translated_genres)

                raw_publisher = volume_info.get("publisher", "Невідоме видавництво")
                clean_publisher = PUBLISHER_MAPPING.get(raw_publisher, raw_publisher)

                authors_list = volume_info.get("authors", ["Автор невідомий"])
                authors_str = ", ".join(authors_list)

                isbn = ""
                identifiers = volume_info.get("industryIdentifiers", [])
                for ident in identifiers:
                    if ident.get("type") == "ISBN_13":
                        isbn = ident.get("identifier")
                        break
                if not isbn and identifiers:
                    isbn = identifiers[0].get("identifier")

                book_data = {
                    "google_id": item.get("id", ""),
                    "title": volume_info.get("title", "Без назви"),
                    "authors": authors_str,
                    "description": volume_info.get("description", "Опис відсутній."),
                    "publisher": clean_publisher,
                    "language": volume_info.get("language", "невідома"),
                    "isbn": isbn,
                    "published_year": volume_info.get("publishedDate", "")[:4],
                    "page_count": volume_info.get("pageCount", 0),
                    "genres": genres_str,
                    "cover_url": volume_info.get("imageLinks", {}).get("thumbnail", "")
                }
                results.append(book_data)

            return results

        except requests.RequestException as e:
            print(f"Помилка запиту: {e}")
            return []