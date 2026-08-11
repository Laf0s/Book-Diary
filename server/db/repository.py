import sqlite3
import uuid
import logging
from contextlib import closing
import hashlib

logger = logging.getLogger(__name__)


class DatabaseCore:
    def __init__(self, full_db_path: str):
        self.db_path = full_db_path

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn


class DatabaseInitializer:
    @staticmethod
    def init_master_db(core: DatabaseCore):
        with closing(core.get_connection()) as conn:
            with conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, username TEXT UNIQUE, password TEXT)"
                )
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS global_books_cache (
                        id TEXT PRIMARY KEY,
                        google_id TEXT, isbn TEXT, title TEXT NOT NULL,
                        authors TEXT, translators TEXT, publisher TEXT, published_year TEXT,
                        description TEXT, genres TEXT, page_count INTEGER, language TEXT,
                        cover_url TEXT, info_link TEXT, series TEXT, author_info TEXT
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS books (
                        id TEXT PRIMARY KEY, user_id TEXT NOT NULL,
                        google_id TEXT, isbn TEXT, title TEXT NOT NULL,
                        authors TEXT, translators TEXT, publisher TEXT, published_year TEXT,
                        description TEXT, genres TEXT, page_count INTEGER, language TEXT,
                        cover_url TEXT, info_link TEXT, series TEXT, author_info TEXT, 
                        last_interaction TEXT, in_queue INTEGER DEFAULT 1, read_count INTEGER DEFAULT 0,  
                        rating INTEGER DEFAULT 0, current_page INTEGER DEFAULT 0, local_cover_path TEXT DEFAULT '',
                        shelf_id TEXT DEFAULT '', grid_row INTEGER DEFAULT -1, grid_col INTEGER DEFAULT -1,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS daily_progress (
                        id TEXT PRIMARY KEY,book_id TEXT NOT NULL,reached_page INTEGER NOT NULL,
                        timestamp TEXT NOT NULL,entry_type TEXT NOT NULL,notes TEXT,
                        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS shelves (
                        id TEXT PRIMARY KEY, user_id TEXT NOT NULL, 
                        name TEXT NOT NULL, bg_image_path TEXT DEFAULT '',
                        columns_count INTEGER DEFAULT 4, row_count INTEGER DEFAULT 7,
                        padding_top INTEGER DEFAULT 50, padding_bottom INTEGER DEFAULT 50,
                        padding_left INTEGER DEFAULT 40, padding_right INTEGER DEFAULT 30,
                        row_spacing INTEGER DEFAULT 45, col_spacing INTEGER DEFAULT 25,
                        card_width INTEGER DEFAULT 110, card_height INTEGER DEFAULT 140,
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                """)


class AuthManager:
    def __init__(self):
        self.core = DatabaseCore("master.db")
        DatabaseInitializer.init_master_db(self.core)

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode('utf-8')).hexdigest()


    def register(self, username, password):
        if not username or not password:
            return None
        try:
            user_id = str(uuid.uuid4())
            hashed_pw = self._hash_password(password)

            with closing(self.core.get_connection()) as conn:
                conn: sqlite3.Connection
                with conn:
                    conn.execute("INSERT INTO users VALUES (?, ?, ?)", (user_id, username, hashed_pw))

            return user_id
        except sqlite3.IntegrityError:
            logger.warning(f"Спроба реєстрації: Користувач {username} вже існує.")
            return None
        except sqlite3.Error as e:
            logger.error(f"Критична помилка БД при реєстрації: {e}")
            return None

    def login(self, username, password):
        try:
            hashed_pw = self._hash_password(password)
            with closing(self.core.get_connection()) as conn:
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE username=? AND password=?", (username, hashed_pw))
                res = cur.fetchone()
                if res:
                    return res["id"]
                return None
        except sqlite3.Error as e:
            logger.error(f"Помилка при логіні: {e}")
            return None

    def get_user(self, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cur = conn.cursor()
                cur.execute("SELECT id, username FROM users WHERE id=?", (user_id,))
                res = cur.fetchone()
                if res:
                    return dict(res)
                return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання користувача: {e}")
            return None

    def update_user(self, user_id: str, fields: dict) -> bool:
        if not fields:
            return False

        if "password" in fields:
            fields["password"] = self._hash_password(fields["password"])

        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [user_id]

        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        f"UPDATE users SET {columns} WHERE id = ?",
                        values
                    )

            return True
        except sqlite3.IntegrityError:
            logger.warning(f"Спроба оновити на зайнятий username")
            return False
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання користувача: {e}")
            return False

    def delete_user(self, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення користувача: {e}")
            return False


class GlobalCatalogRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def save_to_cache(self, book_data: dict) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT OR IGNORE INTO global_books_cache 
                                 (id, google_id, isbn, title, authors, translators, publisher,
                                  published_year, description, genres, page_count, language,
                                  cover_url, info_link, series, author_info)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                 """, (
                                     book_data.get("id"), book_data.get("google_id", ""), book_data.get("isbn", ""),
                                     book_data.get("title", ""), book_data.get("authors", ""), book_data.get("translators", ""),
                                     book_data.get("publisher", ""), book_data.get("published_year", ""),
                                     book_data.get("description", ""), book_data.get("genres", ""),
                                     book_data.get("page_count", 0), book_data.get("language", ""),
                                     book_data.get("cover_url", ""), book_data.get("info_link", ""),
                                     book_data.get("series", ""), book_data.get("author_info", "")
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
                                  OR description LIKE ? LIMIT ?
                               OFFSET ?
                               """, (search_pattern, search_pattern, search_pattern, limit, offset))

                for row in cursor.fetchall():
                    books.append(dict(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка пошуку в глобальному кеші: {e}")
        return books


class BookRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_book(self, book_data: dict, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT INTO books (id, user_id, google_id, isbn, title, authors, translators, publisher,
                                                    published_year, description, genres, page_count, language,
                                                    cover_url, info_link, local_cover_path, shelf_id, grid_row, grid_col,
                                                    series, author_info, last_interaction, in_queue, read_count)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?)
                                 """, (
                                     book_data.get("id"), user_id, book_data.get("google_id", ""), book_data.get("isbn", ""),
                                     book_data.get("title", ""), book_data.get("authors", ""), book_data.get("translators", ""),
                                     book_data.get("publisher", ""), book_data.get("published_year", ""),
                                     book_data.get("description", ""),
                                     book_data.get("genres", ""), book_data.get("page_count", 0), book_data.get("language", ""),
                                     book_data.get("cover_url", ""), book_data.get("info_link", ""),
                                     book_data.get("local_cover_path", ""),
                                     book_data.get("shelf_id", ""), book_data.get("grid_row", -1), book_data.get("grid_col", -1),
                                     book_data.get("series", ""), book_data.get("author_info", ""), book_data.get("in_queue", 1),
                                     book_data.get("read_count", 0)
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
            "cover_url": row["cover_url"] or "",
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
            "read_count": row["read_count"] if row["read_count"] is not None else 0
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

    #temporary unused
    def remove_from_shelf(self, book_id: str, user_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute(
                    "UPDATE books SET shelf_id = '', grid_row = -1, grid_col = -1 WHERE id = ? AND user_id = ?",
                    (book_id, user_id))

    def delete_book(self, book_id: str, user_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("DELETE FROM books WHERE id = ? AND user_id = ?", (book_id, user_id))

    #temporary unused
    def get_books_by_shelf(self, shelf_id: str, user_id: str) -> list[dict]:
        books = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM books WHERE shelf_id = ? AND user_id = ?", (shelf_id, user_id)
                )
                for row in cursor.fetchall():
                    books.append(self._row_to_book(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження книг для полиці: {e}")
        return books

    #temporary unused
    def get_unassigned_books(self, user_id: str) -> list[dict]:
        return self.get_books_by_shelf("", user_id)

    def update_book_fields(self, book_id: str, fields: dict, user_id: str):
        if not fields:
            return
        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [book_id, user_id]

        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute(
                    f"UPDATE books SET {columns}, last_interaction = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?",
                    values
                )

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


class ProgressRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core

    def get_statistics_data(self, user_id: str) -> tuple[int, int, int, int]:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) as total FROM books WHERE user_id = ?", (user_id,))
                total_books = cursor.fetchone()["total"]

                cursor.execute(
                    "SELECT COUNT(*) as finished FROM books WHERE user_id = ? AND current_page >= page_count AND page_count > 0",
                    (user_id,))
                finished_books = cursor.fetchone()["finished"]

                cursor.execute(
                    "SELECT TOTAL(CASE WHEN current_page >= page_count THEN page_count ELSE current_page END) as pages FROM books WHERE user_id = ?",
                    (user_id,))
                total_pages = int(cursor.fetchone()["pages"])

                cursor.execute("""
                               SELECT COUNT(DISTINCT date (dp.timestamp)) as days
                               FROM daily_progress dp
                                        JOIN books b ON dp.book_id = b.id
                               WHERE b.user_id = ?
                               """, (user_id,))
                days_read = cursor.fetchone()["days"]

                return total_books, total_pages, finished_books, days_read
        except sqlite3.Error as e:
            logger.error(f"Помилка розрахунку статистики: {e}")
            return 0, 0, 0, 0

    def add_progress(self, progress_data: dict, book_page_count: int, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id FROM books WHERE id = ? AND user_id = ?",
                                   (progress_data.get("book_id"), user_id))
                    if not cursor.fetchone():
                        logger.error("Спроба додати прогрес до чужої або неіснуючої книги")
                        return False

                    conn.execute('''
                        INSERT INTO daily_progress (id, book_id, reached_page, timestamp, entry_type, notes)
                        VALUES (?, ?, ?, ?, ?, ?)
                        ''',
                        (progress_data.get("id"), progress_data.get("book_id"),
                         progress_data.get("reached_page"), progress_data.get("timestamp"),
                         progress_data.get("entry_type"), progress_data.get("notes", "")
                    ))

                    is_finished = (progress_data.get("reached_page", 0) >= book_page_count) and (book_page_count > 0)
                    if is_finished:
                        conn.execute('''
                                     UPDATE books
                                     SET current_page     = ?,
                                         read_count       = read_count + 1,
                                         in_queue         = 0,
                                         last_interaction = CURRENT_TIMESTAMP
                                     WHERE id = ?
                                       AND user_id = ?
                                     ''', (progress_data.get("reached_page"), progress_data.get("book_id"), user_id))
                    else:
                        conn.execute('''
                                     UPDATE books
                                     SET current_page     = ?,
                                         in_queue         = 1,
                                         last_interaction = CURRENT_TIMESTAMP
                                     WHERE id = ?
                                       AND user_id = ?
                                     ''', (progress_data.get("reached_page"), progress_data.get("book_id"), user_id))
            return True

        except sqlite3.Error as e:
            logger.error(f"Помилка збереження прогресу для книги {progress_data.get('book_id') or ""}: {e}")
            return False

    def get_book_notes(self, book_id: str, user_id: str) -> list[dict]:
        notes_list = []
        try:
            with closing(self.core.get_connection()) as conn:
                conn.row_factory = sqlite3.Row

                cursor = conn.cursor()
                cursor.execute("""
                    SELECT dp.id, dp.book_id, dp.reached_page, dp.notes, dp.timestamp, dp.entry_type 
                    FROM daily_progress dp
                    JOIN books b ON dp.book_id = b.id
                    WHERE dp.book_id = ? AND b.user_id = ? AND dp.entry_type != "progress"
                    ORDER BY dp.timestamp DESC
                               """, (book_id, user_id))

                for row in cursor.fetchall():
                    notes_list.append({
                        "id": row["id"],
                        "book_id": row["book_id"],
                        "reached_page": row["reached_page"],
                        "notes": row["notes"],
                        "timestamp": row["timestamp"],
                        "entry_type": row["entry_type"]
                    })
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження нотаток для книги {book_id}: {e}")

        return notes_list

    def get_progress_by_id(self, entry_id: str, user_id: str) -> dict | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT dp.id, dp.book_id, dp.reached_page, dp.notes, dp.timestamp, dp.entry_type
                               FROM daily_progress dp
                                        JOIN books b ON dp.book_id = b.id
                               WHERE dp.id = ?
                                 AND b.user_id = ?
                               """, (entry_id, user_id))
                row = cursor.fetchone()
                if row:
                    return dict(row)
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання запису прогресу: {e}")
            return None

    def update_progress_fields(self, entry_id: str, fields: dict, user_id: str) -> bool:
        if not fields:
            return False
        columns = ", ".join([f"{k} = ?" for k in fields.keys()])
        values = list(fields.values()) + [entry_id, user_id]
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(f"""
                        UPDATE daily_progress 
                        SET {columns} 
                        WHERE id = ? AND book_id IN (SELECT id FROM books WHERE user_id = ?)
                    """, values)
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка оновлення нотатки: {e}")
            return False

    def delete_progress(self, entry_id: str, user_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 DELETE
                                 FROM daily_progress
                                 WHERE id = ?
                                   AND book_id IN (SELECT id FROM books WHERE user_id = ?)
                                 """, (entry_id, user_id))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення нотатки: {e}")
            return False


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