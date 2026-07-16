import requests
import logging
from models.models import Book
from api_base import BaseBookService
from constants import GENRE_MAPPING, PUBLISHER_MAPPING

logger = logging.getLogger(__name__)


class GoogleBooksService(BaseBookService):
    BASE_URL = "https://www.googleapis.com/books/v1/volumes"

    def __init__(self, api_key: str):
        self.api_key = api_key

    @staticmethod
    def _extract_isbn(identifiers: list) -> str:
        for ident in identifiers:
            if ident.get("type") == "ISBN_13":
                return ident.get("identifier")
        return identifiers[0].get("identifier") if identifiers else ""

    def _map_to_book(self, item: dict) -> Book:
        v_info = item.get("volumeInfo", {})

        genres = ", ".join([GENRE_MAPPING.get(g, g) for g in v_info.get("categories", [])])
        publisher = v_info.get("publisher", "Невідоме видавництво")
        clean_publisher = PUBLISHER_MAPPING.get(publisher, publisher)

        return Book(
            title=v_info.get("title", "Без назви"),
            authors=", ".join(v_info.get("authors", ["Невідомий автор"])),
            page_count=v_info.get("pageCount", 0),
            description=v_info.get("description", "Опис відсутній."),
            publisher=clean_publisher,
            isbn=self._extract_isbn(v_info.get("industryIdentifiers", [])),
            published_year=v_info.get("publishedDate", "")[:4],
            genres=genres,
            cover_url=v_info.get("imageLinks", {}).get("thumbnail", ""),
            google_id=item.get("id", "Відсутній"),
            language = v_info.get("language", "uk"),
            info_link = v_info.get("previewLink", "")
        )

    def search_book(self, query: str, max_results: int = 5, lang_restrict: str = "uk") -> list[Book]:
        params = {
            "q": query,
            "maxResults": max_results
        }
        if lang_restrict:
            params["langRestrict"] = lang_restrict
        if self.api_key:
            params["key"] = self.api_key

        try:
            response = requests.get(self.BASE_URL, params=params, timeout=5)
            response.raise_for_status()
            data = response.json()

            if "items" not in data:
                return []

            return [self._map_to_book(item) for item in data.get("items", [])]

        except requests.RequestException as e:
            logger.error(f"Помилка Google Books API: {e}")
            return []