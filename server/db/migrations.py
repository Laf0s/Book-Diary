from contextlib import closing
from server.db.connection import DatabaseCore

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
                        cover_url TEXT, info_link TEXT, series TEXT, author_info TEXT, format TEXT DEFAULT 'paperback'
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
                        format TEXT DEFAULT 'paperback', status TEXT DEFAULT 'planned',
                        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS reading_logs (
                        id TEXT PRIMARY KEY,book_id TEXT NOT NULL,reached_page INTEGER NOT NULL,
                        pages_read_delta INTEGER NOT NULL,timestamp TEXT NOT NULL,
                        FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
                    )
                """)
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS annotations (
                        id TEXT PRIMARY KEY,book_id TEXT NOT NULL,reached_page INTEGER NOT NULL,
                        text TEXT NOT NULL, entry_type TEXT NOT NULL, timestamp TEXT NOT NULL,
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