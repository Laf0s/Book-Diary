import sqlite3


class DatabaseCore:
    def __init__(self, full_db_path: str):
        self.db_path = full_db_path

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn