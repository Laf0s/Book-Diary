import sys
import logging
from views.gui import BookDiaryWindow
from PyQt6.QtWidgets import QApplication
from controllers.controller import AppController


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
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Запуск програми 'Щоденник Читача'...")

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    main_window = BookDiaryWindow()
    controller = AppController(view_instance=main_window)
    controller.view.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()