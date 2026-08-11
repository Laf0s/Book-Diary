import shutil
from pathlib import Path
from fastapi import UploadFile
import logging

logger = logging.getLogger(__name__)


class FileService:

    BASE_DIR = Path(__file__).resolve().parent.parent
    COVERS_DIR = BASE_DIR / "covers"

    @staticmethod
    def ensure_directories():
        FileService.COVERS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def save_cover(file: UploadFile, filename: str) -> str:

        try:
            FileService.ensure_directories()

            file_path = FileService.COVERS_DIR / filename

            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            logger.info(f"Обкладинку успішно збережено: {file_path}")

            return f"/covers/{filename}"

        except Exception as e:
            logger.error(f"Помилка при збереженні файлу {filename}: {e}")
            return ""

    @staticmethod
    def delete_cover(cover_url: str) -> bool:
        if not cover_url:
            return False

        try:
            filename = Path(cover_url).name
            file_path = FileService.COVERS_DIR / filename

            if file_path.exists() and file_path.is_file():
                file_path.unlink()
                logger.info(f"Обкладинку видалено: {file_path}")
                return True

            return False
        except Exception as e:
            logger.error(f"Помилка при видаленні файлу {cover_url}: {e}")
            return False