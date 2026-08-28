import requests
import logging
import shutil
import json
import sys
from pathlib import Path
import os

logger = logging.getLogger(__name__)


def get_client_data_path() -> Path:

    if getattr(sys, 'frozen', False):
        base_dir = Path(sys.executable).parent
    else:
        base_dir = Path(__file__).resolve().parent.parent.parent

    data_dir = base_dir / "client_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


class FileService:
    APP_DATA_DIR = get_client_data_path()
    COVERS_DIR = APP_DATA_DIR / "covers"
    SHELVES_DIR = APP_DATA_DIR / "shelf_backgrounds"
    SESSION_FILE = APP_DATA_DIR / "session.json"

    ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}

    @staticmethod
    def fetch_image_bytes(url: str) -> bytes | None:
        if not url:
            return None
        try:
            headers = {"User-Agent": "BookDiaryClient/1.0"}
            res = requests.get(url, headers=headers, timeout=5)
            res.raise_for_status()
            return res.content
        except requests.RequestException as e:
            logger.warning(f"Помилка завантаження файлу з {url}: {e}")
            return None

    @classmethod
    def download_cover(cls, url: str, book_id: str) -> str:
        if not url:
            return ""

        cls.COVERS_DIR.mkdir(parents=True, exist_ok=True)

        clean_url = url.split("?")[0]
        extension = Path(clean_url).suffix.lower()
        if extension not in cls.ALLOWED_IMAGE_EXTENSIONS:
            extension = '.jpg'

        filepath = cls.COVERS_DIR / f"{book_id}{extension}"

        if filepath.exists():
            return str(filepath)

        image_bytes = cls.fetch_image_bytes(url)
        if not image_bytes:
            return ""

        try:
            filepath.write_bytes(image_bytes)
            return str(filepath)
        except OSError as e:
            logger.error(f"Помилка збереження обкладинки для книги {book_id}: {e}")
            return ""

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
    def save_session(data: dict) -> bool:
        try:
            FileService.SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
            FileService.SESSION_FILE.write_text(
                json.dumps(data, ensure_ascii=False, indent=4),
                encoding="utf-8"
            )
            return True
        except (OSError, TypeError) as e:
            logger.error(f"Помилка збереження сесії: {e}")
            return False

    @staticmethod
    def load_session() -> dict | None:
        if not FileService.SESSION_FILE.is_file():
            return None
        try:
            content = FileService.SESSION_FILE.read_text(encoding="utf-8")
            return json.loads(content)
        except (json.JSONDecodeError, OSError) as e:
            logger.warning(f"Помилка читання сесії: {e}")
            return None

    @staticmethod
    def file_exists(file_path: str) -> bool:
        if not file_path:
            return False
        return os.path.exists(file_path)