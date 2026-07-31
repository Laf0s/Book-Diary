from pathlib import Path
import requests
import logging
import shutil
import json
import sys

logger = logging.getLogger(__name__)


def get_resource_path(relative_path: str = "") -> Path:
    base_path = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent.parent))
    return base_path / relative_path


def get_app_data_path() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    else:
        return Path(__file__).resolve().parent.parent

class FileService:
    APP_DATA_DIR = get_app_data_path()
    COVERS_DIR = APP_DATA_DIR / "covers"
    SHELVES_DIR = APP_DATA_DIR / "views" / "background"
    DATABASE_DIR = APP_DATA_DIR / "data"
    SESSION_FILE = DATABASE_DIR / "session.json"

    ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}

    @staticmethod
    def fetch_image_bytes(url: str) -> bytes | None:
        if not url:
            return None
        try:
            headers = {"User-Agent": "BookDiaryApp/1.0"}
            res = requests.get(url, headers=headers, timeout=5)
            res.raise_for_status()
            return res.content
        except requests.RequestException as e:
            logger.warning(f"Помилка завантаження файлу з {url}: {e}")
            return None

    @classmethod
    def download_cover(cls, url: str, book_id: str) -> str:
        image_bytes = cls.fetch_image_bytes(url)
        if not image_bytes:
            return ""

        cls.COVERS_DIR.mkdir(parents=True, exist_ok=True)
        clean_url = url.split("?")[0]
        extension = Path(clean_url).suffix.lower()

        if extension not in cls.ALLOWED_IMAGE_EXTENSIONS:
            extension = '.jpg'

        filepath = cls.COVERS_DIR / f"{book_id}{extension}"

        try:
            filepath.write_bytes(image_bytes)
            return str(filepath)
        except OSError as e:
            logger.error(f"Помилка збереження обкладинки для книги {book_id}: {e}")
            return ""

    @staticmethod
    def backup_database(current_db_path: Path, backup_path: Path) -> bool:
        try:
            shutil.copy2(current_db_path, backup_path)
            return True
        except OSError as e:
            logger.error(f"Помилка створення резервної копії бази даних: {e}")
            return False

    @staticmethod
    def restore_database(backup_path: Path, target_db_path: Path) -> bool:
        try:
            shutil.copy2(backup_path, target_db_path)
            return True
        except OSError as e:
            logger.error(f"Помилка відновлення бази даних: {e}")
            return False

    @staticmethod
    def file_exists(path: Path | str) -> bool:
        if not path:
            return False
        return Path(path).is_file()

    @classmethod
    def save_shelf_background(cls, source_path: Path | str, shelf_id: str) -> str:
        if not source_path:
            return ""

        src = Path(source_path)
        if not src.is_file():
            return ""

        cls.SHELVES_DIR.mkdir(parents=True, exist_ok=True)
        extension = src.suffix.lower()
        if extension not in cls.ALLOWED_IMAGE_EXTENSIONS:
            extension = '.jpg'

        dest_path = cls.SHELVES_DIR / f"shelf_{shelf_id}{extension}"
        try:
            shutil.copy2(src, dest_path)
            return str(dest_path)
        except OSError as e:
            logger.error(f"Помилка збереження фону полиці {shelf_id}: {e}")
            return ""

    @staticmethod
    def save_json(file_path: Path, data: dict) -> bool:
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
            return True
        except (OSError, TypeError) as e:
            logger.error(f"Помилка збереження JSON у {file_path}: {e}")
            return False

    @staticmethod
    def load_json(file_path: Path) -> dict | None:
        if not file_path.is_file():
            return None
        try:
            content = file_path.read_text(encoding="utf-8")
            return json.loads(content)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Помилка читання JSON з {file_path}: {e}")
            return None

    @classmethod
    def prepare_db_path(cls, db_filename: str) -> Path:
        db_path = Path(db_filename)
        db_path = cls.DATABASE_DIR / db_path.name
        db_path.parent.mkdir(parents=True, exist_ok=True)
        return db_path