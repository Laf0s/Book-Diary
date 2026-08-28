from enum import Enum
from server.db.connection import DatabaseCore
from contextlib import closing
import sqlite3
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


class BookRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_book(self, book_data: dict, user_id: str) -> bool:
        timestamp = book_data.get("last_interaction")
        interaction_time = (
            timestamp.isoformat()
            if isinstance(timestamp, datetime)
            else timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        )
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT INTO books (id, user_id, google_id, isbn, title, authors, translators, publisher,
                                                    published_year, description, genres, page_count, language,
                                                    cover_url, info_link, local_cover_path, shelf_id, grid_row, grid_col,
                                                    series, author_info, last_interaction, in_queue, read_count, format, status)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                 """, (
                                     book_data.get("id"), user_id, book_data.get("google_id", ""), book_data.get("isbn", ""),
                                     book_data.get("title", ""), book_data.get("authors", ""), book_data.get("translators", ""),
                                     book_data.get("publisher", ""), book_data.get("published_year", ""),
                                     book_data.get("description", ""),
                                     book_data.get("genres", ""), book_data.get("page_count", 0), book_data.get("language", ""),
                                     book_data.get("cover_url", None), book_data.get("info_link", None),
                                     book_data.get("local_cover_path", ""),
                                     book_data.get("shelf_id", ""), book_data.get("grid_row", -1), book_data.get("grid_col", -1),
                                     book_data.get("series", ""), book_data.get("author_info", ""), interaction_time, book_data.get("in_queue", 1),
                                     book_data.get("read_count", 0),
                                     book_data.get("format", "paperback"), book_data.get("status", "planned")
                                 ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка додавання книги {book_data.get('title') or ""}: {e}")
            return False

    @staticmethod
    def _row_to_book(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "title": row["title"],
            "authors": row["authors"] or "",
            "page_count": row["page_count"] or 0,
            "shelf_id": row["shelf_id"] if row["shelf_id"] is not None else "",
            "description": row["description"] or "",
            "publisher": row["publisher"] or "",
            "language": row["language"] or "",
            "isbn": row["isbn"] or "",
            "published_year": row["published_year"] or "",
            "genres": row["genres"] or "",
            "cover_url": row["cover_url"] or None,
            "local_cover_path": row["local_cover_path"] or "",
            "rating": row["rating"] or 0,
            "google_id": row["google_id"] or "",
            "current_page": row["current_page"] or 0,
            "grid_row": row["grid_row"] if row["grid_row"] is not None else -1,
            "grid_col": row["grid_col"] if row["grid_col"] is not None else -1,
            "series": row["series"] or "",
            "translators": row["translators"] or "",
            "author_info": row["author_info"] or "",
            "last_interaction": row["last_interaction"] or "",
            "in_queue": row["in_queue"] if row["in_queue"] is not None else 1,
            "read_count": row["read_count"] if row["read_count"] is not None else 0,
            "format": row["format"] or "paperback",
            "status": row["status"] or "planned"
        }

    def get_all_books(self, user_id: str) -> list[dict]:
        books = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM books WHERE user_id = ?", (user_id,))
                rows = cursor.fetchall()

                for row in rows:
                    books.append(self._row_to_book(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження бібліотеки: {e}")
        return books

    def update_book_position(self, book_id: str, shelf_id: str, row: int, col: int, user_id: str,
                             old_row: int | None = None, old_col: int | None = None, swap_book_id: str | None = None):
        with closing(self.core.get_connection()) as conn:
            with conn:
                if swap_book_id and old_row is not None and old_col is not None:
                    conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ? AND user_id = ?",
                                 (old_row, old_col, swap_book_id, user_id))
                conn.execute("UPDATE books SET shelf_id = ?, grid_row = ?, grid_col = ? WHERE id = ? AND user_id = ?",
                             (shelf_id, row, col, book_id, user_id))

    def delete_book(self, book_id: str, user_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("DELETE FROM books WHERE id = ? AND user_id = ?", (book_id, user_id))


    def update_book_fields(self, book_id: str, fields: dict, user_id: str, update_interaction: bool = False):
        if not fields:
            return False

        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [book_id, user_id]

        interaction_sql = ", last_interaction = CURRENT_TIMESTAMP" if update_interaction else ""

        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        f"UPDATE books SET {columns}{interaction_sql} WHERE id = ? AND user_id = ?",
                        values
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка оновлення полів книги {book_id}: {e}")
            return False

    def get_book_by_id(self, book_id: str, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM books WHERE id = ? AND user_id = ?", (book_id, user_id)
                )
                row = cursor.fetchone()
                if row:
                    return self._row_to_book(row)
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання книги за ID: {e}")
        return None