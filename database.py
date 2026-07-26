import sqlite3
import uuid
import hashlib
import logging
from utils.utils import FileService
from contextlib import closing
from models.models import Book, DailyProgress, Shelf


logger = logging.getLogger(__name__)

class DatabaseCore:
    def __init__(self, db_filename: str):
        self.db_path = FileService.prepare_db_path(db_filename)

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

class DatabaseInitializer:
    """Відповідає виключно за створення схем БД (SRP)."""
    @staticmethod
    def init_master_db(core: DatabaseCore):
        with closing(core.get_connection()) as conn:
            with conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, db_filename TEXT)"
                )

    @staticmethod
    def init_user_db(core: DatabaseCore):
        with closing(core.get_connection()) as conn:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS books (
                        id TEXT PRIMARY KEY, google_id TEXT, isbn TEXT, title TEXT NOT NULL,
                        authors TEXT, translators TEXT, publisher TEXT, published_year TEXT,
                        description TEXT, genres TEXT, page_count INTEGER, language TEXT,
                        cover_url TEXT, info_link TEXT, current_page INTEGER DEFAULT 0,
                        rating INTEGER DEFAULT 0, local_cover_path TEXT, shelf_id TEXT DEFAULT '',
                        grid_row INTEGER DEFAULT -1, grid_col INTEGER DEFAULT -1, series TEXT,
                        author_info TEXT, last_interaction DATETIME DEFAULT CURRENT_TIMESTAMP,
                        in_queue INTEGER DEFAULT 1, read_count INTEGER DEFAULT 0
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS daily_progress (
                        id TEXT PRIMARY KEY, book_id TEXT NOT NULL, reached_page INTEGER NOT NULL,
                        timestamp TEXT NOT NULL, entry_type TEXT NOT NULL, notes TEXT,
                        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS shelves (
                        id TEXT PRIMARY KEY, name TEXT NOT NULL, bg_image_path TEXT DEFAULT '',
                        columns_count INTEGER DEFAULT 4, row_count INTEGER DEFAULT 7,
                        padding_top INTEGER DEFAULT 50, padding_bottom INTEGER DEFAULT 50,
                        padding_left INTEGER DEFAULT 40, padding_right INTEGER DEFAULT 30,
                        row_spacing INTEGER DEFAULT 45, col_spacing INTEGER DEFAULT 25,
                        card_width INTEGER DEFAULT 110, card_height INTEGER DEFAULT 140
                    )
                """)


class AuthManager:
    def __init__(self):
        self.core = DatabaseCore("data/master.db")
        DatabaseInitializer.init_master_db(self.core)

    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode('utf-8')).hexdigest()

    def register(self, username, password):
        if not username or not password:
            return None
        try:
            db_file = f"lib_{uuid.uuid4().hex[:8]}.db"
            hashed_pw = self._hash_password(password)

            with closing(self.core.get_connection()) as conn:
                conn: sqlite3.Connection
                with conn:
                    conn.execute("INSERT INTO users VALUES (?, ?, ?)", (username, hashed_pw, db_file))

            DatabaseInitializer.init_user_db(DatabaseCore(db_file))
            return db_file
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
                cur.execute("SELECT db_filename FROM users WHERE username=? AND password=?", (username, hashed_pw))
                res = cur.fetchone()
                if res:
                    DatabaseInitializer.init_user_db(DatabaseCore(res["db_filename"]))
                    return res["db_filename"]
                return None
        except sqlite3.Error as e:
            logger.error(f"Помилка при логіні: {e}")
            return None

class BookRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_book(self, book: Book) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT INTO books (id, google_id, isbn, title, authors, translators, publisher,
                                                    published_year, description, genres, page_count, language,
                                                    cover_url, info_link, local_cover_path, shelf_id, grid_row, grid_col,
                                                    series, author_info, last_interaction, in_queue, read_count)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?)
                                 """, (
                                     book.id, book.google_id, book.isbn, book.title, book.authors, book.translators,
                                     book.publisher, book.published_year, book.description, book.genres,
                                     book.page_count, book.language, book.cover_url, book.info_link,
                                     book.local_cover_path, book.shelf_id, book.grid_row, book.grid_col,
                                     book.series, book.author_info, book.in_queue, book.read_count
                                 ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка додавання книги {book.title}: {e}")
            return False

    @staticmethod
    def _row_to_book(row: sqlite3.Row) -> Book:
        return Book(
            id=row["id"],
            title=row["title"],
            authors=row["authors"] or "",
            page_count=row["page_count"] or 0,
            shelf_id=row["shelf_id"] if row["shelf_id"] is not None else "",
            description=row["description"] or "",
            publisher=row["publisher"] or "",
            language=row["language"] or "",
            isbn=row["isbn"] or "",
            published_year=row["published_year"] or "",
            genres=row["genres"] or "",
            cover_url=row["cover_url"] or "",
            local_cover_path=row["local_cover_path"] or "",
            rating=row["rating"] or 0,
            google_id=row["google_id"] or "",
            current_page=row["current_page"] or 0,
            grid_row=row["grid_row"] if row["grid_row"] is not None else -1,
            grid_col=row["grid_col"] if row["grid_col"] is not None else -1,
            series=row["series"] or "",
            translators=row["translators"] or "",
            author_info=row["author_info"] or "",
            last_interaction=row["last_interaction"] or "",
            in_queue=row["in_queue"] if row["in_queue"] is not None else 1,
            read_count=row["read_count"] if row["read_count"] is not None else 0
        )

    def get_all_books(self) -> list[Book]:
        books = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM books")
                rows = cursor.fetchall()

                for row in rows:
                    books.append(self._row_to_book(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження бібліотеки: {e}")
        return books

    def toggle_queue_status(self, book_id: int, in_queue: int):
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("UPDATE books SET in_queue = ?, last_interaction = CURRENT_TIMESTAMP WHERE id = ?",
                               (in_queue, book_id))
                conn.commit()
        except sqlite3.Error:
            pass

    def update_book_position(self, book_id: str, shelf_id: str, row: int, col: int, old_row: int | None = None, old_col: int | None = None, swap_book_id: str | None = None):
        with closing(self.core.get_connection()) as conn:
            with conn:
                if swap_book_id and old_row is not None and old_col is not None:
                    conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?",
                                 (old_row, old_col, swap_book_id))
                conn.execute("UPDATE books SET shelf_id = ?, grid_row = ?, grid_col = ? WHERE id = ?",
                             (shelf_id, row, col, book_id))

    def update_rating(self, book_id: str, rating: int):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET rating = ? WHERE id = ?", (rating, book_id))

    def remove_from_shelf(self, book_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET shelf_id = '', grid_row = -1, grid_col = -1 WHERE id = ?", (book_id,))

    def delete_book(self, book_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    def update_local_cover_path(self, book_id: str, path: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET local_cover_path = ? WHERE id = ?", (path, book_id))

    def get_books_by_shelf(self, shelf_id: str) -> list[Book]:
        books = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT * FROM books WHERE shelf_id = ?", (shelf_id,)
                )
                for row in cursor.fetchall():
                    books.append(self._row_to_book(row))
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження книг для полиці: {e}")
        return books

    def get_unassigned_books(self) -> list[Book]:
        return self.get_books_by_shelf("")


class ProgressRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core

    def get_statistics_data(self) -> tuple[int, int, int, int]:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) as total FROM books")
                total_books = cursor.fetchone()["total"]

                cursor.execute(
                    "SELECT COUNT(*) as finished FROM books WHERE current_page >= page_count AND page_count > 0")
                finished_books = cursor.fetchone()["finished"]

                cursor.execute(
                    "SELECT TOTAL(CASE WHEN current_page >= page_count THEN page_count ELSE current_page END) as pages FROM books")
                total_pages = int(cursor.fetchone()["pages"])

                cursor.execute("SELECT COUNT(DISTINCT date(timestamp)) as days FROM daily_progress")
                days_read = cursor.fetchone()["days"]

                return total_books, total_pages, finished_books, days_read
        except sqlite3.Error as e:
            logger.error(f"Помилка розрахунку статистики: {e}")
            return 0, 0, 0, 0

    def add_progress(self, progress: DailyProgress, book_page_count: int):
        time_str = progress.timestamp.isoformat()

        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute('''
                                 INSERT INTO daily_progress (id, book_id, reached_page, timestamp, entry_type, notes)
                                 VALUES (?, ?, ?, ?, ?, ?)
                                 ''',
                                 (progress.id, progress.book_id, progress.reached_page, time_str, progress.entry_type,
                                  progress.notes))

                    is_finished = (progress.reached_page >= book_page_count) and (book_page_count > 0)

                    if is_finished:
                        conn.execute('''
                                     UPDATE books
                                     SET current_page     = ?,
                                         read_count       = read_count + 1,
                                         in_queue         = 0,
                                         last_interaction = CURRENT_TIMESTAMP
                                     WHERE id = ?
                                     ''', (progress.reached_page, progress.book_id))
                    else:
                        conn.execute('''
                                     UPDATE books
                                     SET current_page     = ?,
                                         in_queue         = 1,
                                         last_interaction = CURRENT_TIMESTAMP
                                     WHERE id = ?
                                     ''', (progress.reached_page, progress.book_id))

        except sqlite3.Error as e:
            logger.error(f"Помилка збереження прогресу для книги {progress.book_id}: {e}")

    def get_book_notes(self, book_id: str) -> list[dict]:
        notes_list = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT reached_page, notes, timestamp, entry_type FROM daily_progress WHERE book_id = ? ORDER BY timestamp DESC",
                    (book_id,)
                )
                rows = cursor.fetchall()

                for row in rows:
                    notes_list.append({
                        "reached_page": row["reached_page"],
                        "notes": row["notes"],
                        "timestamp": row["timestamp"],
                        "entry_type": row["entry_type"]
                    })
        except sqlite3.Error as e:
            logger.error(f"Помилка завантаження нотаток для книги {book_id}: {e}")

        return notes_list


class ShelfRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core

    def add_shelf(self, shelf: Shelf) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        """
                        INSERT INTO shelves (id, name, bg_image_path, columns_count, row_count,
                                             padding_top, padding_bottom, padding_left, padding_right,
                                             row_spacing, col_spacing, card_width, card_height)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            shelf.id,
                            shelf.name,
                            shelf.bg_image_path,
                            shelf.columns_count,
                            shelf.row_count,
                            shelf.padding_top,
                            shelf.padding_bottom,
                            shelf.padding_left,
                            shelf.padding_right,
                            shelf.row_spacing,
                            shelf.col_spacing,
                            shelf.card_width,
                            shelf.card_height,
                        ),
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка створення полиці {shelf.name}: {e}")
            return False

    def get_all_shelves(self) -> list[Shelf]:
        shelves = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM shelves")
                for row in cursor.fetchall():
                    shelves.append(
                        Shelf(
                            id=row["id"],
                            name=row["name"],
                            bg_image_path=row["bg_image_path"] or "",
                            columns_count=row["columns_count"],
                            row_count=row["row_count"],
                            padding_top=row["padding_top"],
                            padding_bottom=row["padding_bottom"],
                            padding_left=row["padding_left"],
                            padding_right=row["padding_right"],
                            row_spacing=row["row_spacing"],
                            col_spacing=row["col_spacing"],
                            card_width=row["card_width"] if "card_width" in row.keys() else 110,
                            card_height=row["card_height"] if "card_height" in row.keys() else 140,
                        )
                    )
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання поличок: {e}")
        return shelves

    def delete_shelf(self, shelf_id: str) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute(
                        "UPDATE books SET shelf_id = '', grid_row = -1, grid_col = -1 WHERE shelf_id = ?",
                        (shelf_id,),
                    )
                    conn.execute(
                        "DELETE FROM shelves WHERE id = ?", (shelf_id,)
                    )
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка видалення полиці {shelf_id}: {e}")
            return False

    def get_shelf_by_id(self, shelf_id: str) -> Shelf | None:
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                               SELECT id,
                                      name,
                                      bg_image_path,
                                      columns_count,
                                      row_count,
                                      padding_top,
                                      padding_bottom,
                                      padding_left,
                                      padding_right,
                                      row_spacing,
                                      col_spacing,
                                      card_width,
                                      card_height
                               FROM shelves
                               WHERE id = ?
                               """, (shelf_id,))
                row = cursor.fetchone()
                if row:
                    return Shelf(
                        id=row[0],
                        name=row[1],
                        bg_image_path=row[2] or "",
                        columns_count=row[3],
                        row_count=row[4],
                        padding_top=row[5],
                        padding_bottom=row[6],
                        padding_left=row[7],
                        padding_right=row[8],
                        row_spacing=row[9],
                        col_spacing=row[10],
                        card_width=row[11],
                        card_height=row[12]
                    )
            return None
        except sqlite3.Error as e:
            logger.error(f"Помилка отримання полиці за ID {shelf_id}: {e}")
            return None

    def update_shelf(self, shelf) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 UPDATE shelves
                                 SET name          = ?,
                                     bg_image_path = ?,
                                     columns_count = ?,
                                     row_count     = ?,
                                     padding_top   = ?,
                                     padding_left  = ?,
                                     row_spacing   = ?,
                                     col_spacing   = ?,
                                     card_width    = ?,
                                     card_height   = ?
                                 WHERE id = ?
                                 """, (
                                     shelf.name,
                                     shelf.bg_image_path,
                                     shelf.columns_count,
                                     shelf.row_count,
                                     shelf.padding_top,
                                     shelf.padding_left,
                                     shelf.row_spacing,
                                     shelf.col_spacing,
                                     shelf.card_width,
                                     shelf.card_height,
                                     shelf.id
                                 ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка оновлення полиці {shelf.id}: {e}")
            return False