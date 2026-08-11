import sys
import logging
import os
from dotenv import load_dotenv
from PyQt6.QtWidgets import QApplication
from client.controllers.controller import AppController


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("../app.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )

def main():
    load_dotenv()

    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Запуск програми 'Щоденник Читача'...")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    google_api_key = os.getenv("GOOGLE_BOOKS_API_KEY", "")

    controller = AppController(google_api_key=google_api_key)
    controller.view.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()