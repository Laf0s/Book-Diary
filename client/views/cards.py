from client.utils.utils import FileService
from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout
from PyQt6.QtGui import QDrag, QPixmap
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData


class ClickableLabel(QLabel):
    clicked = pyqtSignal()
    CLICK_THRESHOLD = 5

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.press_pos = None

    def mousePressEvent(self, event):
        self.press_pos = event.pos()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.press_pos and (event.pos() - self.press_pos).manhattanLength() < self.CLICK_THRESHOLD:
            self.clicked.emit()
        self.press_pos = None
        super().mouseReleaseEvent(event)


class DraggableBookCard(QFrame):
    DEFAULT_BG = "background-color: rgba(30, 41, 59, 0.8); border-radius: 4px; color: white; font-size: 24px;"
    STAR_STYLE = "color: #F59E0B; font-size: 14px; font-weight: bold; background: transparent;"
    DRAG_THRESHOLD = 15

    def __init__(self, book, show_stars=False, card_width=110, card_height=140):
        super().__init__()
        self.book = book
        self.card_width = card_width
        self.card_height = card_height
        self.show_stars = show_stars
        self.drag_start_position = None
        self._init_frame_properties()
        self._setup_ui()

    def _init_frame_properties(self):
        self.setFixedSize(self.card_width, self.card_height)
        self.setStyleSheet("background: transparent; border: none;")

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        self.cover = self._create_cover()
        layout.addWidget(self.cover)

        self.stars_container = self._create_stars()
        layout.addWidget(self.stars_container)

    def _create_cover(self) -> ClickableLabel:
        cover = ClickableLabel()
        cover_height = max(50, self.card_height - 25)
        cover.setFixedSize(self.card_width, cover_height)
        cover.setScaledContents(True)
        cover.setCursor(Qt.CursorShape.PointingHandCursor)

        if FileService.file_exists(self.book.local_cover_path):
            cover.setPixmap(QPixmap(self.book.local_cover_path))
        else:
            cover.setText("?")
            cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cover.setStyleSheet(self.DEFAULT_BG)

        return cover

    def _create_stars(self) -> QLabel:
        stars = QLabel()
        stars.setFixedHeight(20)
        stars.setAlignment(Qt.AlignmentFlag.AlignCenter)

        rating = getattr(self.book, 'rating', 0)
        if self.show_stars and isinstance(rating, int) and rating > 0:
            stars.setText("★" * rating)
            stars.setStyleSheet(self.STAR_STYLE)

        return stars

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start_position = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton):  # type: ignore
            return
        if not self.drag_start_position:
            return
        if (event.pos() - self.drag_start_position).manhattanLength() < 15:
            return

        self._execute_drag()

    def _execute_drag(self):
        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(str(self.book.id))
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.setHotSpot(self.drag_start_position)

        self.drag_start_position = None
        drag.exec(Qt.DropAction.MoveAction)