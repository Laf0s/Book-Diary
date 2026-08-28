from enum import Enum
from server.db.connection import DatabaseCore
from contextlib import closing
import sqlite3
import logging
import uuid

logger = logging.getLogger(__name__)

class BookFormat(str, Enum):
    PAPERBACK = "paperback"
    HARDCOVER = "hardcover"
    EBOOK = "ebook"
    AUDIOBOOK = "audiobook"


class GlobalCatalogRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def save_to_cache(self, book_data: dict) -> bool:
        catalog_id = book_data.get("id")
        if not catalog_id:
            source_id = book_data.get("google_id") or book_data.get("info_link") or book_data.get("title")
            catalog_id = f"catalog:{uuid.uuid5(uuid.NAMESPACE_URL, str(source_id))}"
        book_data["id"] = catalog_id
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT OR IGNORE INTO global_books_cache 
                                 (id, google_id, isbn, title, authors, translators, publisher,
                                  published_year, description, genres, page_count, language,
                                  cover_url, info_link, series, author_info, format)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                 """, (
                                     catalog_id, book_data.get("google_id", ""), book_data.get("isbn", ""),
                                     book_data.get("title", ""), book_data.get("authors", ""), book_data.get("translators", ""),
                                     book_data.get("publisher", ""), book_data.get("published_year", ""),
                                     book_data.get("description", ""), book_data.get("genres", ""),
                                     book_data.get("page_count", 0), book_data.get("language", ""),
                                     book_data.get("cover_url", None), book_data.get("info_link", None),
                                     book_data.get("series", ""), book_data.get("author_info", ""),
                                     book_data.get("format") or "paperback"
                                 ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка збереження в глобальний кеш: {e}")
            return False

    def get_from_cache_by_id(self, book_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM global_books_cache WHERE id = ?", (book_id,))
                row = cursor.fetchone()
                if row:
                    return dict(row)
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання з кешу {book_id}: {e}")
            return None

    def search_books(self, query: str, limit: int = 10, offset: int = 0) -> list[dict]:
        books = []
        search_pattern = f"%{query}%"
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT *
                               FROM global_books_cache
                               WHERE title LIKE ?
                                  OR authors LIKE ?
                                  OR series LIKE ?
                                  OR description LIKE ? LIMIT ?
                               OFFSET ?
                               """, (search_pattern, search_pattern, search_pattern, search_pattern, limit, offset))

                for row in cursor.fetchall():
                    book = dict(row)
                    if not book.get("id"):
                        source_id = book.get("google_id") or book.get("info_link") or book.get("title")
                        book["id"] = f"catalog:{uuid.uuid5(uuid.NAMESPACE_URL, str(source_id))}"
                    book["format"] = book.get("format") or "paperback"
                    books.append(book)
        except sqlite3.Error as e:
            logger.error(f"Помилка пошуку в глобальному кеші: {e}")
        return books