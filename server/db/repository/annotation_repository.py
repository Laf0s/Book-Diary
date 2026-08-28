from contextlib import closing
import sqlite3
from datetime import datetime, timezone
import logging
from server.db.connection import DatabaseCore

logger = logging.getLogger(__name__)

class AnnotationRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_annotation(self, ann_data: dict, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id FROM books WHERE id = ? AND user_id = ?",
                                   (ann_data.get("book_id"), user_id))
                    if not cursor.fetchone():
                        logger.error("Спроба додати нотатку до чужої або неіснуючої книги")
                        return False

                    timestamp = ann_data.get("timestamp")
                    actual_timestamp = (
                        timestamp.isoformat()
                        if isinstance(timestamp, datetime)
                        else timestamp or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                    )

                    cursor.execute('''
                                   INSERT INTO annotations (id, book_id, reached_page, text, entry_type, timestamp)
                                   VALUES (?, ?, ?, ?, ?, ?)
                                   ''', (
                                       ann_data.get("id"), ann_data.get("book_id"), ann_data.get("reached_page"),
                                       ann_data.get("text"), ann_data.get("entry_type"), actual_timestamp
                                   ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка збереження нотатки/цитати: {e}")
            return False

    def get_annotations_by_book(self, book_id: str, user_id: str, entry_type: str | None = None) -> list[dict]:
        annotations = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()

                if entry_type:
                    cursor.execute("""
                                   SELECT a.*
                                   FROM annotations a
                                            JOIN books b ON a.book_id = b.id
                                   WHERE a.book_id = ?
                                     AND b.user_id = ?
                                     AND a.entry_type = ?
                                   ORDER BY a.timestamp DESC
                                   """, (book_id, user_id, entry_type))
                else:
                    cursor.execute("""
                                   SELECT a.*
                                   FROM annotations a
                                            JOIN books b ON a.book_id = b.id
                                   WHERE a.book_id = ?
                                     AND b.user_id = ?
                                   ORDER BY a.timestamp DESC
                                   """, (book_id, user_id))

                for row in cursor.fetchall():
                    annotations.append(dict(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання анотацій: {e}")
        return annotations

    def get_annotation_by_id(self, entry_id: str, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT a.*
                               FROM annotations a
                                        JOIN books b ON a.book_id = b.id
                               WHERE a.id = ?
                                 AND b.user_id = ?
                               """, (entry_id, user_id))
                row = cursor.fetchone()
                if row:
                    return dict(row)
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання нотатки/цитати {entry_id}: {e}")
            return None

    def update_annotation_fields(self, entry_id: str, fields: dict, user_id: str) -> bool:
        if not fields:
            return False

        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [entry_id, user_id]

        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(f"""
                        UPDATE annotations 
                        SET {columns} 
                        WHERE id = ? AND book_id IN (SELECT id FROM books WHERE user_id = ?)
                    """, values)
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка оновлення нотатки/цитати: {e}")
            return False

    def delete_annotation(self, entry_id: str, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 DELETE
                                 FROM annotations
                                 WHERE id = ?
                                   AND book_id IN (SELECT id FROM books WHERE user_id = ?)
                                 """, (entry_id, user_id))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення нотатки/цитати: {e}")
            return False