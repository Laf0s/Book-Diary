from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Settings:
    APP_NAME: str = "Book Diary API"
    APP_VERSION: str = "1.0.0"

    DB_NAME: str = "master.db"

    KSD_BASE_URL: str = "https://ksd.ua"
    DEFAULT_USER_AGENT: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )


settings = Settings()