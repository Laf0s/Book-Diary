import sqlite3
from models.models import Book, DailyProgress


class DatabaseManager:
    def __init__(self, db_filename: str = "book_diary.db"):
        self.db_filename = db_filename
        self._create_tables()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_filename)
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _create_tables(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS books(
                   id TEXT PRIMARY KEY,
                   title TEXT NOT NULL,
                   authors TEXT, 
                   page_count INTEGER,
                   description TEXT,
                   publisher TEXT,
                   language TEXT,
                   isbn TEXT,
                   published_year TEXT,
                   genres TEXT,
                   cover_url TEXT,
                   local_cover_path TEXT,
                   rating INTEGER DEFAULT 0,
                   google_id TEXT,
                   current_page INTEGER DEFAULT 0,
                   grid_row INTEGER DEFAULT 0, 
                   grid_col INTEGER DEFAULT 0 
                )
            ''')

            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_progress(
                   id TEXT PRIMARY KEY,
                   book_id TEXT NOT NULL,
                   reached_page INTEGER NOT NULL,
                   date_logged TEXT NOT NULL,
                   notes TEXT,
                   FOREIGN KEY (book_id) REFERENCES books (id) ON DELETE CASCADE
                   )
               ''')
            conn.commit()

    def add_book(self, book: Book):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                           INSERT INTO books (id, title, authors, page_count, description, publisher,
                                              language, isbn, published_year, genres, cover_url,
                                              local_cover_path, rating, google_id, current_page, grid_row, grid_col)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                           ''', (book.id, book.title, book.authors, book.page_count, book.description,
                                 book.publisher, book.language, book.isbn, book.published_year,
                                 book.genres, book.cover_url, book.local_cover_path, book.rating,
                                 book.google_id, book.current_page, book.grid_row, book.grid_col))
            conn.commit()

    def get_all_books(self) -> list[Book]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM books")
            rows = cursor.fetchall()

            books = []
            for row in rows:
                book = Book(
                    id=row[0],  # id
                    title=row[1], authors=row[2], page_count=row[3], description=row[4],
                    publisher=row[5], language=row[6], isbn=row[7], published_year=row[8],
                    genres=row[9], cover_url=row[10], local_cover_path=row[11],
                    rating=row[12], google_id=row[13], current_page=row[14],
                    grid_row=row[15], grid_col=row[16]
                )
                books.append(book)
            return books

    def add_progress(self, progress: DailyProgress):
        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute('''
                           INSERT INTO daily_progress (id, book_id, reached_page, date_logged, notes)
                           VALUES (?, ?, ?, ?, ?)
                           ''', (progress.id, progress.book_id, progress.reached_page,
                                 progress.date_logged.isoformat(), progress.notes))

            cursor.execute('''
                           UPDATE books
                           SET current_page = ?
                           WHERE id = ?
                           ''', (progress.reached_page, progress.book_id))

            conn.commit()

    def update_rating(self, book_id: int, rating: int):
        with sqlite3.connect(self.db_name) as conn:
            conn.execute("UPDATE books SET rating = ? WHERE id = ?", (rating, book_id))
            conn.commit()