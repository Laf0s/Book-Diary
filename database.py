import sqlite3
import uuid
import hashlib
import logging
from pathlib import Path
from contextlib import closing
from models.models import Book, DailyProgress


logger = logging.getLogger(__name__)

class DatabaseCore:
    def __init__(self, db_filename: str):
        self.db_path = Path(db_filename)

        if "data" not in self.db_path.parts:
            self.db_path = Path("data") / self.db_path.name

        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

class AuthManager:
    def __init__(self):
        self.core = DatabaseCore("data/master.db")
        self._create_tables()

    def _create_tables(self):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, db_filename TEXT)")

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
                return res["db_filename"] if res else None
        except sqlite3.Error as e:
            logger.error(f"Помилка при логіні: {e}")
            return None

class BookRepository:
    def __init__(self, core: DatabaseCore):
        self.core = core
        self._create_tables()

    def _create_tables(self):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS books (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        google_id TEXT,
                        isbn TEXT,
                        title TEXT NOT NULL,
                        authors TEXT,
                        translators TEXT,
                        publisher TEXT,
                        published_year TEXT,
                        description TEXT,
                        genres TEXT,
                        page_count INTEGER,
                        language TEXT,
                        cover_url TEXT,
                        info_link TEXT,
                        current_page INTEGER DEFAULT 0,
                        rating INTEGER DEFAULT 0,
                        local_cover_path TEXT,
                        grid_row INTEGER DEFAULT -1,
                        grid_col INTEGER DEFAULT -1,
                        series TEXT,
                        author_info TEXT,
                        last_interaction DATETIME DEFAULT CURRENT_TIMESTAMP,
                        in_queue INTEGER DEFAULT 1,
                        read_count INTEGER DEFAULT 0
                    )
                """)

    def add_book(self, book: Book) -> bool:
        try:
            with closing(self.core.get_connection()) as conn:
                with conn:
                    conn.execute("""
                                 INSERT INTO books (google_id, isbn, title, authors, translators, publisher,
                                                    published_year, description, genres, page_count, language,
                                                    cover_url, info_link, local_cover_path, series, author_info,
                                                    last_interaction, in_queue, read_count)
                                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?, ?)
                                 """, (
                                     book.google_id, book.isbn, book.title, book.authors, book.translators,
                                     book.publisher, book.published_year, book.description, book.genres,
                                     book.page_count,
                                     book.language, book.cover_url, book.info_link, book.local_cover_path, book.series,
                                     book.author_info, book.in_queue, book.read_count
                                 ))
            return True
        except sqlite3.Error as e:
            logger.error(f"Помилка додавання книги {book.title}: {e}")
            return False

    def get_all_books(self) -> list[Book]:
        books = []
        try:
            with closing(self.core.get_connection()) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM books")
                rows = cursor.fetchall()

                for row in rows:
                    book = Book(
                        id=row["id"], title=row["title"], authors=row["authors"],
                        page_count=row["page_count"], description=row["description"],
                        publisher=row["publisher"], language=row["language"],
                        isbn=row["isbn"], published_year=row["published_year"],
                        genres=row["genres"], cover_url=row["cover_url"],
                        local_cover_path=row["local_cover_path"], rating=row["rating"],
                        google_id=row["google_id"], current_page=row["current_page"],
                        grid_row=row["grid_row"], grid_col=row["grid_col"],
                        series=row["series"] or "",
                        translators=row["translators"] or "",
                        author_info=row["author_info"] or "",
                        last_interaction = row["last_interaction"] or "",
                        in_queue = row["in_queue"] if row["in_queue"] is not None else 1,
                        read_count = row["read_count"] if row["read_count"] is not None else 0
                    )
                    books.append(book)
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

    def update_book_position(self, book_id: str, row: int, col: int, old_row: int | None = None, old_col: int | None = None, swap_book_id: str | None = None):
        with closing(self.core.get_connection()) as conn:
            with conn:
                if swap_book_id and old_row is not None and old_col is not None:
                    conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?",
                                 (old_row, old_col, swap_book_id))
                conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?",
                             (row, col, book_id))

    def update_rating(self, book_id: str, rating: int):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET rating = ? WHERE id = ?", (rating, book_id))

    def remove_from_shelf(self, book_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET grid_row = -1, grid_col = -1 WHERE id = ?", (book_id,))

    def delete_book(self, book_id: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    def update_local_cover_path(self, book_id: str, path: str):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute("UPDATE books SET local_cover_path = ? WHERE id = ?", (path, book_id))

class ProgressRepository:

    def __init__(self, core: DatabaseCore):
        self.core = core
        self._create_tables()

    def _create_tables(self):
        with closing(self.core.get_connection()) as conn:
            with conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS daily_progress
                        (
                            id TEXT PRIMARY KEY,
                            book_id TEXT NOT NULL,
                            reached_page INTEGER NOT NULL,
                            timestamp TEXT NOT NULL,
                            entry_type TEXT NOT NULL,
                            notes EXT,
                            FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                     )
                 ''')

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