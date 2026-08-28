from contextlib import closing
import sqlite3
import hashlib
import uuid
import logging
from server.db.connection import DatabaseCore


logger = logging.getLogger(__name__)


class AuthManager:
    def __init__(self, core: DatabaseCore):
        self.core = core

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