from pathlib import Path
import requests
import logging
import shutil

logger = logging.getLogger(__name__)

class FileService:
    BASE_DIR = Path(__file__).resolve().parent.parent
    COVERS_DIR = BASE_DIR / "covers"

    @staticmethod
    def fetch_image_bytes(url: str) -> bytes | None:
        if not url:
            return None
        try:
            res = requests.get(url, timeout=3)
            res.raise_for_status()
            return res.content
        except requests.RequestException as e:
            logger.warning(f"Помилка завантаження байтів з {url}: {e}")
            return None

    @staticmethod
    def download_cover(url: str, book_id: str) -> str:
        if not url:
            return ""

        FileService.COVERS_DIR.mkdir(parents=True, exist_ok=True)
        clean_url = url.split("?")[0]
        extension = Path(clean_url).suffix.lower()

        if extension not in ['.jpg', '.jpeg', '.png', '.webp']:
            extension = '.jpg'

        filepath = FileService.COVERS_DIR / f"{book_id}{extension}"

        try:
            res = requests.get(url, timeout=5)
            res.raise_for_status()
            filepath.write_bytes(res.content)
            return str(filepath)
        except requests.RequestException as e:
            logger.error(f"Помилка завантаження обкладинки для книги {book_id}: {e}")
            return ""

    @staticmethod
    def backup_database(current_db_path: str, backup_path: str) -> bool:
        try:
            shutil.copy2(current_db_path, backup_path)
            return True
        except Exception as e:
            logger.error(f"Помилка резервного копіювання бази: {e}")
            return False

    @staticmethod
    def restore_database(backup_path: str, target_db_path: str) -> bool:
        try:
            shutil.copy2(backup_path, target_db_path)
            FileService.COVERS_DIR.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Помилка відновлення бази даних: {e}")
            return False

    @staticmethod
    def file_exists(path_str: str) -> bool:
        return Path(path_str).exists() if path_str else False