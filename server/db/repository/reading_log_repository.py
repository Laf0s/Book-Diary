from contextlib import closing
import sqlite3
from datetime import datetime, timezone
import logging
from server.db.connection import DatabaseCore

logger = logging.getLogger(__name__)


class ReadingLogRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_log(self, log_data: dict, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id, current_page, page_count FROM books WHERE id = ? AND user_id = ?",
                                   (log_data.get("book_id"), user_id))
                    book = cursor.fetchone()
                    if not book:
                        return False

                    current_page = book["current_page"]
                    page_count = book["page_count"]
                    reached_page = log_data.get("reached_page", 0)

                    delta = max(0, reached_page - current_page)

                    timestamp = log_data.get("timestamp")
                    actual_timestamp = (
                        timestamp.isoformat()
                        if isinstance(timestamp, datetime)
                        else timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                    )

                    cursor.execute('''
                                   INSERT INTO reading_logs (id, book_id, reached_page, pages_read_delta, timestamp)
                                   VALUES (?, ?, ?, ?, ?)
                                   ''', (log_data.get("id"), log_data.get("book_id"), reached_page, delta,
                                         actual_timestamp))

                    new_status = 'completed' if page_count > 0 and reached_page >= page_count else 'reading'
                    read_count_increment = 1 if new_status == 'completed' else 0

                    cursor.execute('''
                                   UPDATE books
                                   SET current_page     = ?,
                                       status           = ?,
                                       read_count       = read_count + ?,
                                       in_queue         = 0,
                                       last_interaction = ?
                                   WHERE id = ?
                                   ''', (reached_page, new_status, read_count_increment, actual_timestamp, log_data.get("book_id")))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка збереження логу читання: {e}")
            return False

    def get_logs_by_book(self, book_id: str, user_id: str) -> list[dict]:
        logs = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT rl.*
                               FROM reading_logs rl
                                        JOIN books b ON rl.book_id = b.id
                               WHERE rl.book_id = ?
                                 AND b.user_id = ?
                               ORDER BY rl.timestamp DESC
                               """, (book_id, user_id))
                for row in cursor.fetchall():
                    logs.append(dict(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання логів: {e}")
        return logs

    def get_log_by_id(self, log_id: str, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT rl.*
                               FROM reading_logs rl
                                        JOIN books b ON rl.book_id = b.id
                               WHERE rl.id = ?
                                 AND b.user_id = ?
                               """, (log_id, user_id))
                row = cursor.fetchone()
                if row:
                    return dict(row)
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання логу {log_id}: {e}")
            return None

    def delete_log(self, log_id: str, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 DELETE
                                 FROM reading_logs
                                 WHERE id = ?
                                   AND book_id IN (SELECT id FROM books WHERE user_id = ?)
                                 """, (log_id, user_id))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення логу читання: {e}")
            return False