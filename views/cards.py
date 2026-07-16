from utils.utils import FileService
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout
from PyQt6.QtGui import QDrag, QPixmap
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData


class ClickableLabel(QLabel):
    clicked = pyqtSignal()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.press_pos = None

    def mousePressEvent(self, event):
        self.press_pos = event.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.press_pos and (event.pos() - self.press_pos).manhattanLength() < 5:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class DraggableBookCard(QFrame):
    DEFAULT_BG = "background-color: rgba(30, 41, 59, 0.8); border-radius: 4px; color: white; font-size: 24px;"
    STAR_STYLE = "color: #F59E0B; font-size: 14px; font-weight: bold; background: transparent;"

    def __init__(self, book, show_stars=False):
        super().__init__()
        self.book = book
        self.setFixedSize(100, 165)
        self.setStyleSheet("background: transparent; border: none;")
        self.drag_start_position = None
        self._setup_ui(show_stars)

    def _setup_ui(self, show_stars):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.cover = ClickableLabel()
        self.cover.setFixedSize(100, 140)
        self.cover.setScaledContents(True)
        self.cover.setCursor(Qt.CursorShape.PointingHandCursor)

        if FileService.file_exists(self.book.local_cover_path):
            self.cover.setPixmap(QPixmap(self.book.local_cover_path))
        else:
            self.cover.setText("?")
            self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.cover.setStyleSheet(
                "background-color: rgba(30, 41, 59, 0.8); border-radius: 4px; color: white; font-size: 24px;")

        layout.addWidget(self.cover)

        self.stars_container = QLabel()
        self.stars_container.setFixedHeight(20)
        self.stars_container.setAlignment(Qt.AlignmentFlag.AlignCenter)

        rating = getattr(self.book, 'rating', 0)
        if show_stars and isinstance(rating, int) and rating > 0:
            self.stars_container.setText("★" * rating)
            self.stars_container.setStyleSheet(self.STAR_STYLE)
        else:
            self.stars_container.setText("")

        layout.addWidget(self.stars_container)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start_position = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton):return
        if not self.drag_start_position: return
        if (event.pos() - self.drag_start_position).manhattanLength() < 15: return

        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(str(self.book.id))
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.setHotSpot(event.pos())
        drag.exec(Qt.DropAction.MoveAction)
