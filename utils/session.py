import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class SessionManager:
    SESSION_FILE = Path("session.json")

    @staticmethod
    def save_session(username: str):
        try:
            SessionManager.SESSION_FILE.write_text(
                json.dumps({"last_user": username}),
                encoding="utf-8"
            )
        except Exception as e:
            logger.error(f"Помилка збереження сесії: {e}")

    @staticmethod
    def get_last_user() -> str | None:
        if SessionManager.SESSION_FILE.exists():
            try:
                content = SessionManager.SESSION_FILE.read_text(encoding="utf-8")
                data = json.loads(content)
                return data.get("last_user")

            except (json.JSONDecodeError, OSError) as e:
                logger.warning(f"Файл сесії пошкоджено або не читається: {e}. Скидання сесії.")
                return None
        return None

    @staticmethod
    def clear_session():
        if SessionManager.SESSION_FILE.exists():
            try:
                SessionManager.SESSION_FILE.unlink()
            except OSError as e:
                logger.error(f"Не вдалося видалити файл сесії: {e}")