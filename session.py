import logging
from client.utils.utils import FileService

logger = logging.getLogger(__name__)

class SessionManager:
    _cached_user = None
    _cached_shelf = ""
    _is_loaded = False

    @classmethod
    def _load_if_needed(cls):
        if not cls._is_loaded:
            data = FileService.load_json(FileService.SESSION_FILE) or {}
            cls._cached_user = data.get("last_user")
            cls._cached_shelf = data.get("current_shelf_id", "")
            cls._is_loaded = True

    @classmethod
    def save_session(cls, username: str, current_shelf_id: str = ""):
        cls._cached_user = username
        cls._cached_shelf = current_shelf_id
        cls._is_loaded = True

        data = {
            "last_user": username,
            "current_shelf_id": current_shelf_id
        }
        FileService.save_json(FileService.SESSION_FILE, data)

    @classmethod
    def get_last_user(cls) -> str | None:
        cls._load_if_needed()
        return cls._cached_user

    @classmethod
    def get_current_shelf_id(cls) -> str:
        cls._load_if_needed()
        return cls._cached_shelf

    @classmethod
    def save_current_shelf(cls, shelf_id: str):
        cls._load_if_needed()
        cls._cached_shelf = shelf_id
        if cls._cached_user:
            cls.save_session(cls._cached_user, shelf_id)