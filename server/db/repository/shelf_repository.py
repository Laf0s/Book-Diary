from contextlib import closing
import sqlite3
import logging
from server.db.connection import DatabaseCore

logger = logging.getLogger(__name__)


class ShelfRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_shelf(self, shelf_data: dict, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO shelves (id, user_id, name, bg_image_path, columns_count, row_count,
                                             padding_top, padding_bottom, padding_left, padding_right,
                                             row_spacing, col_spacing, card_width, card_height)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            shelf_data.get("id"), user_id, shelf_data.get("name"), shelf_data.get("bg_image_path", ""),
                            shelf_data.get("columns_count", 4), shelf_data.get("row_count", 7),
                            shelf_data.get("padding_top", 50), shelf_data.get("padding_bottom", 50),
                            shelf_data.get("padding_left", 40), shelf_data.get("padding_right", 30),
                            shelf_data.get("row_spacing", 45), shelf_data.get("col_spacing", 25),
                            shelf_data.get("card_width", 110), shelf_data.get("card_height", 140),
                        ),
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка створення полиці {shelf_data.get('name') or ""}: {e}")
            return False

    def get_all_shelves(self, user_id: str) -> list[dict]:
        shelves = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM shelves WHERE user_id = ?", (user_id,))
                for row in cursor.fetchall():
                    shelves.append({
                        "id": row["id"],
                        "name": row["name"],
                        "bg_image_path": row["bg_image_path"] or "",
                        "columns_count": row["columns_count"],
                        "row_count": row["row_count"],
                        "padding_top": row["padding_top"],
                        "padding_bottom": row["padding_bottom"],
                        "padding_left": row["padding_left"],
                        "padding_right": row["padding_right"],
                        "row_spacing": row["row_spacing"],
                        "col_spacing": row["col_spacing"],
                        "card_width": row["card_width"] if "card_width" in row.keys() else 110,
                        "card_height": row["card_height"] if "card_height" in row.keys() else 140
                    })
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання поличок: {e}")
        return shelves

    def delete_shelf(self, shelf_id: str, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        "UPDATE books SET shelf_id = '', grid_row = -1, grid_col = -1 WHERE shelf_id = ? AND user_id = ?",
                        (shelf_id, user_id)
                    )
                    conn.execute(
                        "DELETE FROM shelves WHERE id = ? AND user_id = ?", (shelf_id, user_id)
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення полиці {shelf_id}: {e}")
            return False

    def get_shelf_by_id(self, shelf_id: str, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT id, name, bg_image_path, columns_count, row_count,
                                      padding_top, padding_bottom, padding_left, padding_right,
                                      row_spacing, col_spacing, card_width, card_height
                               FROM shelves
                               WHERE id = ? AND user_id = ?
                               """, (shelf_id, user_id))
                row = cursor.fetchone()
                if row:
                    return {
                        "id": row["id"],
                        "name": row["name"],
                        "bg_image_path": row["bg_image_path"] or "",
                        "columns_count": row["columns_count"],
                        "row_count": row["row_count"],
                        "padding_top": row["padding_top"],
                        "padding_bottom": row["padding_bottom"],
                        "padding_left": row["padding_left"],
                        "padding_right": row["padding_right"],
                        "row_spacing": row["row_spacing"],
                        "col_spacing": row["col_spacing"],
                        "card_width": row["card_width"] if "card_width" in row.keys() else 110,
                        "card_height": row["card_height"] if "card_height" in row.keys() else 140
                    }
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання полиці за ID {shelf_id}: {e}")
            return None

    def update_shelf(self, shelf_id: str, fields: dict, user_id: str) -> bool:
        if not fields:
            return False

        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [shelf_id, user_id]
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        f"UPDATE shelves SET {columns} WHERE id = ? AND user_id = ?",
                        values
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка оновлення полиці {shelf_id}: {e}")
            return False