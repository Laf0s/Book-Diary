import copy

from PyQt6.QtWidgets import (QMainWindow, QWidget, QLineEdit, QListWidget,
                             QLabel, QTabWidget, QStackedWidget,
                             QScrollArea, QTextEdit, QComboBox,
                             QGraphicsDropShadowEffect, QGridLayout, QFileDialog, QListWidgetItem,
                             QVBoxLayout, QFrame, QHBoxLayout, QPushButton, QMenu, QSpinBox)
from PyQt6.QtGui import QFont, QColor, QIcon, QPixmap, QPainter, QPainterPath
from PyQt6.QtCore import QSize, QTimer, Qt, QEventLoop
from views.cards import DraggableBookCard
from client.utils.utils import FileService, get_resource_path

BG_MAIN = "#2A2118"  # Темне дерево / Еспресо (основний фон)
BG_CARD = "#3D3124"  # Кавовий / Тепле дерево (картки)
BG_INPUT = "#1F1812" # Темний горіх (поля вводу)
TEXT_MAIN = "#E8E2D9" # Світлий пергамент (основний текст)
TEXT_MUTED = "#A89F91" # Приглушений бежево-сірий
ACCENT = "#8B5A2B"    # Червоне дерево / Темна латунь (акцентні кнопки)
ACCENT_HOVER = "#6B421C" # Темніший акцент для наведення
DANGER = "#8B3A3A"    # Класичний бордовий / Цегляний (видалення, помилки)
SUCCESS = "#4A6B48"   # Темно-зелений, як сукно на столі (успіх)
WARNING = "#B8860B"   # Темне золото

class BaseOverlay(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.setStyleSheet("background-color: rgba(42, 33, 24, 190);")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        parent = self.parent()
        if parent is not None:
            self.resize(parent.size())

class ToastOverlay(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.hide()
        self.setStyleSheet("background-color: rgba(42, 33, 24, 190);")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def show_message(self, text, msg_type="error", duration=3000):
        self.setText(text)
        bg_color = DANGER if msg_type == "error" else SUCCESS if msg_type == "success" else ACCENT
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg_color}; color: white; padding: 12px 24px;
                border-radius: 8px; font-size: 14px; font-weight: bold;
            }}
        """)
        self.adjustSize()
        parent_widget = self.parent()
        if parent_widget is not None:
            x = (parent_widget.width() - self.width()) // 2
            y = parent_widget.height() - self.height() - 40
            self.move(x, y)
        self.raise_()
        self.show()
        self.timer.start(duration)


class ActionOverlay(BaseOverlay):
    def __init__(self, parent):
        super().__init__(parent)
        self.result = False
        if parent is not None:
            self.setFixedSize(parent.size())

        self.card = QFrame(self)
        self.card.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #544434;")
        self.card.setFixedSize(350, 180)

        card_layout = QVBoxLayout(self)
        card_layout.setContentsMargins(20, 20, 20, 20)

        self.msg_lbl = QLabel()
        self.msg_lbl.setStyleSheet(f"color: {TEXT_MAIN}; font-size: 15px;")
        self.msg_lbl.setWordWrap(True)
        self.msg_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(self.msg_lbl)

        btn_layout = QHBoxLayout()
        self.no_btn = QPushButton("Скасувати")
        self.no_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.no_btn.setStyleSheet(
            f"background-color: #5C4E40; color: {TEXT_MAIN}; padding: 10px; border-radius: 6px; font-weight: bold;")

        self.yes_btn = QPushButton("Підтвердити")
        self.yes_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.yes_btn.setStyleSheet(
            f"background-color: {DANGER}; color: white; padding: 10px; border-radius: 6px; font-weight: bold;")

        btn_layout.addWidget(self.no_btn)
        btn_layout.addWidget(self.yes_btn)
        card_layout.addLayout(btn_layout)

    def show_confirm(self, title, message):
        self.msg_lbl.setText(f"<b>{title}</b><br>{message}")
        self.raise_()
        self.show()

        self.result = False
        loop = QEventLoop()

        def on_yes():
            self.result = True
            self.hide()
            loop.quit()

        def on_no():
            self.result = False
            self.hide()
            loop.quit()

        self.yes_btn.clicked.connect(on_yes)
        self.no_btn.clicked.connect(on_no)

        loop.exec()

        self.yes_btn.clicked.disconnect()
        self.no_btn.clicked.disconnect()
        return self.result


class NotesOverlay(BaseOverlay):
    def __init__(self, parent):
        super().__init__(parent)
        if parent is not None:
            self.setFixedSize(parent.size())

        card = QFrame(self)
        card.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #544434;")
        card.setFixedSize(500, 450)

        layout = QVBoxLayout(self)
        layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignCenter)

        card_layout = QVBoxLayout(card)

        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {TEXT_MAIN};")
        card_layout.addWidget(self.title_lbl)

        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setStyleSheet(
            f"background-color: {BG_INPUT}; border-radius: 5px; padding: 10px; color: {TEXT_MAIN}; border: none;")
        card_layout.addWidget(self.text_area)

        self.close_btn = QPushButton("Закрити")
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: white; padding: 10px; border-radius: 6px; font-weight: bold;")
        self.close_btn.clicked.connect(self.hide)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(self.close_btn)
        card_layout.addLayout(btn_layout)

    def show_notes(self, title, text):
        self.title_lbl.setText(f"Нотатки: {title}")
        self.text_area.setText(text if text else "Нотаток ще немає.")
        self.raise_()
        self.show()


class ShelfWidget(QWidget):
    def __init__(self, window):
        super().__init__()
        self.window = window
        self.setAcceptDrops(True)
        self.bg_pixmap = None
        self.aspect_ratio = 1.0

        self.current_shelf = None
        self.current_books = []
        self.show_stars = False
        self.on_click_callback = None
        self.book_cards = []

    def set_shelf_data(self, shelf, books, show_stars, on_click_callback):
        self.current_shelf = shelf
        self.current_books = books
        self.show_stars = show_stars
        self.on_click_callback = on_click_callback
        self._rebuild_cards()

    def set_background(self, image_path: str):
        if image_path:
            self.bg_pixmap = QPixmap(image_path)
            if not self.bg_pixmap.isNull():
                self.aspect_ratio = self.bg_pixmap.height() / self.bg_pixmap.width()
        else:
            self.bg_pixmap = None
            self.aspect_ratio = 1.0

        self._update_dimensions()
        self.update()

    def _update_dimensions(self):
        if self.bg_pixmap and not self.bg_pixmap.isNull() and self.width() > 0:
            target_height = int(self.width() * self.aspect_ratio)
            if self.height() != target_height:
                self.setFixedHeight(target_height)
        self._reposition_cards()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_dimensions()

    def _rebuild_cards(self):
        for card, _, _ in self.book_cards:
            card.deleteLater()
        self.book_cards.clear()

        if not self.current_shelf:
            return

        for book in self.current_books:
            if book.grid_row >= 0 and book.grid_col >= 0:
                card = DraggableBookCard(
                    book=book,
                    show_stars=self.show_stars,
                    card_width=self.current_shelf.card_width,
                    card_height=self.current_shelf.card_height
                )

                callback = self.on_click_callback
                if callable(callback):
                    card.cover.clicked.connect(lambda bk=book, cb=callback: cb(bk))

                card.setParent(self)
                card.show()
                self.book_cards.append((card, book.grid_row, book.grid_col))

        self._reposition_cards()

    def _reposition_cards(self):
        if not self.current_shelf or not self.book_cards or self.width() == 0:
            return

        scale = self.width() / 1000.0

        act_pad_left = int(self.current_shelf.padding_left * scale)
        act_pad_top = int(self.current_shelf.padding_top * scale)
        act_w = int(self.current_shelf.card_width * scale)
        act_h = int(self.current_shelf.card_height * scale)
        act_col_sp = int(self.current_shelf.col_spacing * scale)
        act_row_sp = int(self.current_shelf.row_spacing * scale)

        extra_h = 25 if self.show_stars else 0

        for card, row, col in self.book_cards:
            x = act_pad_left + col * (act_w + act_col_sp)
            y = act_pad_top + row * (act_h + act_row_sp)

            if hasattr(card, 'cover'):
                card.cover.setFixedSize(act_w, act_h)

            if card.layout() is not None:
                card.layout().setAlignment(card.cover, Qt.AlignmentFlag.AlignTop)

            card.setFixedSize(act_w, act_h + extra_h)

            card.move(x, y)

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.bg_pixmap and not self.bg_pixmap.isNull():
            scaled_pixmap = self.bg_pixmap.scaled(
                self.width(), self.height(),
                Qt.AspectRatioMode.IgnoreAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            painter.drawPixmap(0, 0, scaled_pixmap)
        else:
            painter.fillRect(self.rect(), QColor(BG_MAIN))

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasText():
            book_id = event.mimeData().text()
            pos = event.position().toPoint()
            if hasattr(self.window, 'controller') and self.window.controller:
                self.window.controller.drop_book_at_position(book_id, pos.x(), pos.y())
            event.acceptProposedAction()
        else:
            event.ignore()


class ShelfSettingsOverlay(BaseOverlay):
    def __init__(self, parent):
        super().__init__(parent)
        self.current_shelf = None
        self.on_changed_callback = lambda *args: None

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addStretch()

        self.panel = QFrame(self)
        self.panel.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD}; 
                border-left: 1px solid #544434; 
            }}
        """)
        self.panel.setFixedWidth(420)

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(25, 25, 25, 25)

        title = QLabel("<b>Налаштування полиці</b>")
        title.setStyleSheet(f"font-size: 18px; color: {TEXT_MAIN}; margin-bottom: 5px;")
        panel_layout.addWidget(title)

        input_style = f"""
                    QLineEdit, QSpinBox {{
                        background-color: {BG_INPUT}; 
                        color: {TEXT_MAIN}; 
                        border: 1px solid #544434; 
                        border-radius: 6px; 
                        padding: 4px 8px; 
                        font-size: 14px;
                        min-height: 32px; 
                    }}
                    QSpinBox::up-button, QSpinBox::down-button {{
                        width: 0px; 
                    }}
                """

        def create_spinbox(val, min_v, max_v):
            sb = QSpinBox()
            sb.setRange(min_v, max_v)
            sb.setValue(val)
            sb.setStyleSheet(input_style)
            sb.setCursor(Qt.CursorShape.SizeVerCursor)
            sb.valueChanged.connect(self.trigger_live_update)
            return sb

        panel_layout.addWidget(QLabel("Назва полиці:"))
        self.name_input = QLineEdit()
        self.name_input.setStyleSheet(input_style)
        self.name_input.textChanged.connect(self.trigger_live_update)
        panel_layout.addWidget(self.name_input)

        rc_layout = QHBoxLayout()
        self.rows_input = create_spinbox(3, 1, 20)
        self.cols_input = create_spinbox(5, 1, 20)

        r_box = QVBoxLayout()
        r_box.addWidget(QLabel("Рядки:"))
        r_box.addWidget(self.rows_input)
        c_box = QVBoxLayout()
        c_box.addWidget(QLabel("Стовпчики:"))
        c_box.addWidget(self.cols_input)
        rc_layout.addLayout(r_box)
        rc_layout.addLayout(c_box)
        panel_layout.addLayout(rc_layout)

        pad_layout = QHBoxLayout()
        self.pad_top = create_spinbox(20, 0, 500)
        self.pad_left = create_spinbox(20, 0, 500)

        pt_box = QVBoxLayout()
        pt_box.addWidget(QLabel("Зсув зверху:"))
        pt_box.addWidget(self.pad_top)
        pl_box = QVBoxLayout()
        pl_box.addWidget(QLabel("Зсув зліва:"))
        pl_box.addWidget(self.pad_left)
        pad_layout.addLayout(pt_box)
        pad_layout.addLayout(pl_box)
        panel_layout.addLayout(pad_layout)

        sp_layout = QHBoxLayout()
        self.row_sp = create_spinbox(15, 0, 200)
        self.col_sp = create_spinbox(15, 0, 200)

        rs_box = QVBoxLayout()
        rs_box.addWidget(QLabel("Інтервал рядків:"))
        rs_box.addWidget(self.row_sp)
        cs_box = QVBoxLayout()
        cs_box.addWidget(QLabel("Інтервал стовпчиків:"))
        cs_box.addWidget(self.col_sp)
        sp_layout.addLayout(rs_box)
        sp_layout.addLayout(cs_box)
        panel_layout.addLayout(sp_layout)

        book_size_layout = QHBoxLayout()
        self.book_w_input = create_spinbox(120, 50, 400)
        self.book_h_input = create_spinbox(180, 50, 600)

        bw_box = QVBoxLayout()
        bw_box.addWidget(QLabel("Ширина книги:"))
        bw_box.addWidget(self.book_w_input)

        bh_box = QVBoxLayout()
        bh_box.addWidget(QLabel("Висота книги:"))
        bh_box.addWidget(self.book_h_input)

        book_size_layout.addLayout(bw_box)
        book_size_layout.addLayout(bh_box)
        panel_layout.addLayout(book_size_layout)

        self.toggle_stars_btn = QPushButton("Показати оцінки")
        self.toggle_stars_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_stars_btn.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #544434; padding: 10px; border-radius: 6px; color: {TEXT_MAIN}; font-weight: bold;")
        panel_layout.addWidget(self.toggle_stars_btn)

        self.bg_btn = QPushButton("Змінити фонову текстуру...")
        self.bg_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.bg_btn.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #544434; padding: 10px; border-radius: 6px; color: {TEXT_MAIN}; font-weight: bold;")
        self.bg_btn.clicked.connect(self.choose_bg)
        panel_layout.addWidget(self.bg_btn)

        close_btn = QPushButton("Готово")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: white; padding: 12px; border-radius: 8px; font-weight: bold; border: none;")
        close_btn.clicked.connect(self.hide)
        panel_layout.addWidget(close_btn)

        panel_layout.addStretch()

        main_layout.addWidget(self.panel)


    def open_settings(self, shelf, on_changed_callback):
        parent = self.parent()
        if parent is not None:
            self.resize(parent.size())

        self.current_shelf = copy.deepcopy(shelf)
        self.on_changed_callback = on_changed_callback

        fields_map = {
            self.name_input: shelf.name,
            self.rows_input: shelf.row_count,
            self.cols_input: shelf.columns_count,
            self.pad_top: shelf.padding_top,
            self.pad_left: shelf.padding_left,
            self.row_sp: shelf.row_spacing,
            self.col_sp: shelf.col_spacing,
            self.book_w_input: shelf.card_width,
            self.book_h_input: shelf.card_height
        }

        for widget, value in fields_map.items():
            widget.blockSignals(True)
            if isinstance(widget, QLineEdit):
                widget.setText(value)
            else:
                widget.setValue(value)
            widget.blockSignals(False)

        self.raise_()
        self.show()

    def choose_bg(self):
        path, _ = QFileDialog.getOpenFileName(self, "Вибрати фон полиці", "", "Images (*.png *.jpg *.jpeg)")
        if path and self.current_shelf:
            self.current_shelf.bg_image_path = path
            self.bg_btn.setText(f"Фон: {path.split('/')[-1]}")
            if self.on_changed_callback:
                self.on_changed_callback(self.current_shelf)

    def trigger_live_update(self):
        if not self.current_shelf:
            return

        self.current_shelf.name = self.name_input.text().strip()
        self.current_shelf.row_count = self.rows_input.value()
        self.current_shelf.columns_count = self.cols_input.value()
        self.current_shelf.padding_top = self.pad_top.value()
        self.current_shelf.padding_left = self.pad_left.value()
        self.current_shelf.row_spacing = self.row_sp.value()
        self.current_shelf.col_spacing = self.col_sp.value()
        self.current_shelf.card_width = self.book_w_input.value()
        self.current_shelf.card_height = self.book_h_input.value()

        self.on_changed_callback(self.current_shelf)


class ShelfCardWidget(QFrame):
    def __init__(self, bg_path, parent=None):
        super().__init__(parent)
        self.bg_path = bg_path
        self.setFixedSize(170, 120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setStyleSheet(f"""
            ShelfCardWidget {{ border: 2px solid #544434; border-radius: 8px; background: transparent; }}
            ShelfCardWidget:hover {{ border: 2px solid {ACCENT}; }}
        """)

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 8, 8)
        painter.setClipPath(path)

        pixmap = QPixmap(self.bg_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                                   Qt.TransformationMode.SmoothTransformation)
            x = (scaled.width() - self.width()) // 2
            y = (scaled.height() - self.height()) // 2
            cropped = scaled.copy(x, y, self.width(), self.height())
            painter.drawPixmap(0, 0, cropped)
        else:
            painter.fillRect(self.rect(), QColor(BG_MAIN))

        painter.setClipping(False)
        super().paintEvent(event)


class SelectShelfOverlay(BaseOverlay):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_shelf_id = None
        self.shelves_data = []
        self.on_shelf_created = None
        self.on_shelf_deleted = None
        self.loop = None

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card = QFrame(self)
        card.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #544434;")
        card.setFixedSize(650, 520)
        layout.addWidget(card)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 20, 20, 20)

        self.title_lbl = QLabel("<b>Керування полицями</b>")
        self.title_lbl.setStyleSheet(f"font-size: 18px; color: {TEXT_MAIN}; margin-bottom: 10px;")
        card_layout.addWidget(self.title_lbl)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        self._create_empty_grid()
        card_layout.addWidget(self.scroll)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        cancel_btn = QPushButton("Закрити")
        cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel_btn.setStyleSheet(
            "background-color: #5C4E40; color: white; padding: 8px 20px; border-radius: 6px; font-weight: bold;")
        cancel_btn.clicked.connect(self.hide)
        btn_layout.addWidget(cancel_btn)
        card_layout.addLayout(btn_layout)

    def _create_empty_grid(self):
        old_widget = self.scroll.widget()
        if old_widget is not None:
            old_widget.setParent(None)
            old_widget.deleteLater()

        scroll_widget = QWidget()
        scroll_widget.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(scroll_widget)
        self.grid_layout.setSpacing(15)
        self.scroll.setWidget(scroll_widget)

    def show_select_shelf(self, shelves, title="Керування полицями", create_cb=None, delete_cb=None):
        parent = self.parent()
        if parent is not None:
            self.resize(parent.size())

        self.shelves_data = shelves
        self.on_shelf_created = create_cb
        self.on_shelf_deleted = delete_cb
        self.title_lbl.setText(f"<b>{title}</b>")

        self.refresh_grid()

        self.raise_()
        self.show()

        loop = QEventLoop()
        self.loop = loop
        loop.exec()
        return self.selected_shelf_id

    def refresh_grid(self):
        self._create_empty_grid()

        row, col = 0, 0

        add_card = QFrame()
        add_card.setFixedSize(170, 120)
        add_card.setCursor(Qt.CursorShape.PointingHandCursor)
        add_card.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_INPUT};
                border: 2px dashed #544434;
                border-radius: 8px;
            }}
            QFrame:hover {{ border: 2px dashed {ACCENT}; }}
        """)
        add_layout = QVBoxLayout(add_card)
        add_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        plus_lbl = QLabel("+")
        plus_lbl.setStyleSheet(f"font-size: 28px; color: {ACCENT}; border: none;")
        plus_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        add_text = QLabel("<b>Створити полицю</b>")
        add_text.setStyleSheet(f"font-size: 12px; color: {TEXT_MAIN}; border: none;")
        add_text.setAlignment(Qt.AlignmentFlag.AlignCenter)

        add_layout.addWidget(plus_lbl)
        add_layout.addWidget(add_text)
        add_card.mousePressEvent = lambda e: self._on_create_clicked()

        self.grid_layout.addWidget(add_card, row, col)
        col += 1

        for shelf in self.shelves_data:
            if shelf.bg_image_path:
                bg_path = shelf.bg_image_path
            else:
                bg_path = str(get_resource_path("views/background/shelf_bg.png"))
            bg_path = bg_path.replace("\\", "/")

            shelf_card = ShelfCardWidget(bg_path)

            c_layout = QVBoxLayout(shelf_card)
            c_layout.setContentsMargins(8, 8, 8, 8)

            name_lbl = QLabel(f"<b>{shelf.name}</b>")
            name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            name_lbl.setWordWrap(True)
            name_lbl.setStyleSheet(f"""
                            background-color: rgba(42, 33, 24, 0.85); 
                            color: {TEXT_MAIN}; 
                            padding: 4px; 
                            border-radius: 4px; 
                            font-size: 13px;
                            border: none;
                        """)

            grid_info = QLabel(f"{shelf.row_count}x{shelf.columns_count}")
            grid_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            grid_info.setStyleSheet(
                f"background-color: rgba(42, 33, 24, 0.7); color: {TEXT_MUTED}; font-size: 10px; border-radius: 3px; border: none;")
            
            c_layout.addWidget(name_lbl)
            c_layout.addStretch()
            c_layout.addWidget(grid_info)

            def make_left_click_handler(s_id):
                def handler(event):
                    if event.button() == Qt.MouseButton.LeftButton:
                        self._on_shelf_clicked(s_id)

                return handler

            shelf_card.mousePressEvent = make_left_click_handler(shelf.id)

            shelf_card.customContextMenuRequested.connect(
                lambda pos, s_id=shelf.id, widget=shelf_card: self._show_context_menu(pos, s_id, widget))

            self.grid_layout.addWidget(shelf_card, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1

    def _on_create_clicked(self):
        if callable(self.on_shelf_created):
            new_shelf = self.on_shelf_created()
            if new_shelf:
                self.shelves_data.append(new_shelf)
                self.refresh_grid()

    def _on_shelf_clicked(self, shelf_id):
        self.selected_shelf_id = shelf_id
        self.hide()
        if hasattr(self, 'loop') and self.loop.isRunning():
            self.loop.quit()

    def _show_context_menu(self, pos, shelf_id, card_widget):
        menu = QMenu(self)
        delete_action = menu.addAction("Видалити полицю")
        action = menu.exec(card_widget.mapToGlobal(pos))
        if action == delete_action:
            if callable(self.on_shelf_deleted):
                success = self.on_shelf_deleted(shelf_id)
                if success:
                    self.shelves_data = [s for s in self.shelves_data if s.id != shelf_id]
                    self.refresh_grid()


class BookDiaryWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.shelf_settings_overlay = ShelfSettingsOverlay(self)
        self.current_search_results = []
        self.login_username_input = None
        self.login_password_input = None
        self.toggle_pwd_btn = None
        self.login_btn = None
        self.register_btn = None
        self.user_lbl = None
        self.logout_btn = None
        self.tabs = None
        self.search_input = None
        self.search_btn = None
        self.current_cover = None
        self.title_lbl = None
        self.author_lbl = None
        self.progress_lbl = None
        self.notes_input = None
        self.page_input = None
        self.update_progress_btn = None
        self.show_notes_btn = None
        self.save_quick_notes_btn = None
        self.unread_list = None
        self.toggle_stars_btn = self.shelf_settings_overlay.toggle_stars_btn
        self.grid_widget = None
        self.detail_back_btn = None
        self.detail_cover = None
        self.detail_title = None
        self.detail_author = None
        self.detail_publisher = None
        self.detail_year = None
        self.detail_isbn = None
        self.detail_genres = None
        self.detail_pages = None
        self.detail_rating = None
        self.details_tabs = None
        self.detail_desc = None
        self.detail_notes = None
        self.detail_start_btn = None
        self.detail_remove_btn = None
        self.local_search_input = None
        self.sort_combo = None
        self.all_books_list = None
        self.add_to_shelf_btn = None
        self.delete_btn = None
        self.lbl_stat_total_books = None
        self.lbl_stat_total_pages = None
        self.lbl_stat_finished_books = None
        self.lbl_stat_days_read = None
        self.refresh_stats_btn = None
        self.export_btn = None
        self.import_btn = None
        self.search_back_btn = None
        self.search_results_list = None
        self.add_selected_btn = None
        self.card_days_read = None
        self.card_finished_books = None
        self.card_total_pages = None
        self.card_total_books = None
        self.previous_page_index = None
        self.select_shelf_btn = None
        self.create_shelf_btn = None
        self.shelf_settings_btn = None

        self.setWindowTitle("Книжковий щоденник")
        self.resize(1100, 750)
        self.setStyleSheet(f"background-color: {BG_MAIN}; color: {TEXT_MAIN};")

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.login_page = self.create_login_page()
        self.main_app_page = self.create_main_app_page()
        self.details_page = self.create_details_page()
        self.search_page = self.create_search_results_page()


        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.main_app_page)
        self.stack.addWidget(self.details_page)
        self.stack.addWidget(self.search_page)

        self.toast = ToastOverlay(self)
        self.confirm_overlay = ActionOverlay(self)
        self.notes_overlay = NotesOverlay(self)
        self.select_shelf_overlay = SelectShelfOverlay(self)

    @staticmethod
    def _create_stat_card(title, color):
        card = QFrame()
        card.setStyleSheet(
            f"background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 8px; padding: 15px;")
        layout = QVBoxLayout(card)
        layout.addWidget(QLabel(f"<b style='font-size: 14px; color: #94A3B8;'>{title}:</b>"))
        val_lbl = QLabel("0")
        val_lbl.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {color};")
        layout.addWidget(val_lbl)
        return card, val_lbl

    @staticmethod
    def _create_detail_label(text, font_size=12, text_wrap=False):
        lbl = QLabel(text)
        lbl.setFont(QFont("Arial", font_size))
        lbl.setStyleSheet(f"color: {TEXT_MUTED};")
        if text_wrap:
            lbl.setWordWrap(True)
        return lbl

    @staticmethod
    def create_btn(text, bg_color, click_handler=None):
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"background-color: {bg_color}; color: white; border-radius: 5px; "
            f"padding: 8px 15px; font-weight: bold; border: none;"
        )
        if click_handler:
            btn.clicked.connect(click_handler)
        return btn

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'toast') and self.toast.isVisible():
            self.toast.move((self.width() - self.toast.width()) // 2, self.height() - self.toast.height() - 40)
        if hasattr(self, 'confirm_overlay'): self.confirm_overlay.setFixedSize(self.size())
        if hasattr(self, 'notes_overlay'): self.notes_overlay.setFixedSize(self.size())
        if hasattr(self, 'shelf_settings_overlay'): self.shelf_settings_overlay.setFixedSize(self.size())
        if hasattr(self, 'select_shelf_overlay'): self.select_shelf_overlay.setFixedSize(self.size())

    def connect_signals(self, **kwargs):
        self.login_btn.clicked.connect(kwargs['login'])
        self.register_btn.clicked.connect(kwargs['register'])
        self.logout_btn.clicked.connect(kwargs['logout'])
        self.search_btn.clicked.connect(kwargs['search'])

        self.update_progress_btn.clicked.connect(kwargs['update_progress'])
        self.show_notes_btn.clicked.connect(kwargs['show_notes'])
        self.save_quick_notes_btn.clicked.connect(kwargs['save_notes'])

        self.toggle_stars_btn.clicked.connect(kwargs['toggle_stars'])
        self.select_shelf_btn.clicked.connect(kwargs['select_shelf'])
        self.add_to_shelf_btn.clicked.connect(kwargs['add_to_shelf'])
        self.shelf_settings_btn.clicked.connect(kwargs['shelf_settings'])
        self.delete_btn.clicked.connect(kwargs['delete_book'])

        self.detail_remove_btn.clicked.connect(kwargs['remove_from_shelf'])
        self.refresh_stats_btn.clicked.connect(kwargs['refresh_stats'])
        self.export_btn.clicked.connect(kwargs['export_db'])
        self.import_btn.clicked.connect(kwargs['import_db'])

        self.local_search_input.textChanged.connect(kwargs['search_text_changed'])
        self.sort_combo.currentTextChanged.connect(kwargs['sort_changed'])
        if 'add_searched_book' in kwargs:
            self.add_selected_btn.clicked.connect(kwargs['add_searched_book'])
        if 'start_details' in kwargs:
            self.detail_start_btn.clicked.connect(kwargs['start_details'])
        if 'open_details' in kwargs:
            open_cb = kwargs['open_details']
            self.all_books_list.itemDoubleClicked.connect(
                lambda item: open_cb(item.data(Qt.ItemDataRole.UserRole))
            )
        if 'start_reading' in kwargs:
            self.unread_list.itemDoubleClicked.connect(kwargs['start_reading'])
        if 'save_rating' in kwargs:
            self.detail_rating.currentIndexChanged.connect(kwargs['save_rating'])

    def show_toast(self, message, msg_type):
        self.toast.show_message(message, msg_type)

    def confirm_action(self, title, message):
        return self.confirm_overlay.show_confirm(title, message)

    def show_notes_dialog(self, title, text):
        self.notes_overlay.show_notes(title, text)

    def show_progress_dialog(self, current_page, max_page):
        page_text = self.page_input.text().strip()
        notes = self.notes_input.toPlainText().strip()

        if not page_text:
            page_val = current_page
        else:
            try:
                page_val = int(page_text)
                if (max_page > 0) and (page_val > max_page):
                    page_val = max_page
            except ValueError:
                self.show_toast("Введіть коректний номер сторінки!", "error")
                return 0, "", False

        return page_val, notes, True

    def get_quick_notes_text(self):
        return self.notes_input.toPlainText().strip()

    def clear_quick_notes(self):
        self.notes_input.clear()
        self.page_input.clear()

    def ask_save_file_path(self, title, default_name):
        path, _ = QFileDialog.getSaveFileName(self, title, default_name, "SQLite (*.db)")
        return path

    def ask_open_file_path(self, title):
        path, _ = QFileDialog.getOpenFileName(self, title, "", "SQLite (*.db)")
        return path

    def get_selected_book_from_list(self):
        current_item = self.all_books_list.currentItem()
        return current_item.data(Qt.ItemDataRole.UserRole) if current_item else None

    @staticmethod
    def get_book_from_item(item):
        return item.data(Qt.ItemDataRole.UserRole)

    def go_to_main_screen(self):
        self.stack.setCurrentIndex(1)
        self.tabs.setCurrentIndex(0)

    def go_back(self):
        if hasattr(self, 'previous_page_index'):
            self.stack.setCurrentIndex(self.previous_page_index)
        else:
            self.stack.setCurrentIndex(1)

    def go_to_details_tab(self):
        self.previous_page_index = self.stack.currentIndex()
        self.stack.setCurrentIndex(2)
        self.details_tabs.setCurrentIndex(0)

    def show_search_results_view(self, results):
        self.search_results_list.clear()
        self.current_search_results = results

        for r in results:
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 110))
            item.setData(Qt.ItemDataRole.UserRole, r)
            self.search_results_list.addItem(item)

            widget = QWidget()
            widget.setStyleSheet("background: transparent;")
            layout = QHBoxLayout(widget)
            layout.setContentsMargins(10, 10, 10, 10)

            cover_lbl = QLabel()
            cover_lbl.setFixedSize(60, 90)
            cover_lbl.setStyleSheet(f"background-color: {BG_INPUT}; border: 1px solid #544434; border-radius: 4px;")
            cover_lbl.setScaledContents(True)

            if r.cover_url:
                image_bytes = FileService.fetch_image_bytes(r.cover_url)
                if image_bytes:
                    pixmap = QPixmap()
                    pixmap.loadFromData(image_bytes)
                    cover_lbl.setPixmap(pixmap)

            layout.addWidget(cover_lbl)

            text_layout = QVBoxLayout()
            text_layout.setAlignment(Qt.AlignmentFlag.AlignVCenter)
            text_layout.setSpacing(4)

            title_lbl = QLabel(f"<b style='font-size: 16px; color: {TEXT_MAIN};'>{r.title}</b>")
            author_lbl = QLabel(f"<span style='font-size: 14px; color: {TEXT_MUTED};'>{r.authors}</span>")

            year = getattr(r, 'published_year', 'Н/Д')
            pages = getattr(r, 'page_count', 'Н/Д')
            details_lbl = QLabel(
                f"<span style='font-size: 12px; color: #9E9283;'>Рік: {year} &nbsp;|&nbsp; Сторінок: {pages}</span>")

            text_layout.addWidget(title_lbl)
            text_layout.addWidget(author_lbl)
            text_layout.addWidget(details_lbl)

            layout.addLayout(text_layout)
            layout.addStretch()

            self.search_results_list.setItemWidget(item, widget)

        self.stack.setCurrentIndex(3)

    def get_selected_search_result(self):
        current_item = self.search_results_list.currentItem()
        return current_item.data(Qt.ItemDataRole.UserRole) if current_item else None

    def set_login_defaults(self, username):
        self.login_username_input.setText(username)

    def set_user_label(self, username):
        self.user_lbl.setText(f"Користувач: {username}")

    def reset_login_screen(self):
        self.login_username_input.clear()
        self.login_password_input.clear()
        self.stack.setCurrentIndex(0)
        self.tabs.setCurrentIndex(0)

    def get_login_credentials(self):
        return self.login_username_input.text().strip(), self.login_password_input.text().strip()

    def get_list_filters(self):
        return self.local_search_input.text().lower().strip(), self.sort_combo.currentText()

    def get_search_query(self):
        return self.search_input.text().strip()

    def set_toggle_stars_button_text(self, show_stars):
        self.toggle_stars_btn.setText("Сховати оцінки" if show_stars else "Показати оцінки")

    def update_statistics_display(self, total_books, total_pages, finished_books, days_read):
        self.lbl_stat_total_books.setText(str(total_books))
        self.lbl_stat_total_pages.setText(str(total_pages))
        self.lbl_stat_finished_books.setText(str(finished_books))
        self.lbl_stat_days_read.setText(str(days_read))

    def update_details_page(self, book, notes_text):
        self.detail_title.setText(book.title)
        self.detail_author.setText(f"Автор: {book.authors}")
        self.detail_publisher.setText(f"Видавництво: {book.publisher}")
        self.detail_year.setText(f"Рік: {book.published_year}")
        self.detail_isbn.setText(f"ISBN: {book.isbn}")
        self.detail_genres.setText(f"Жанри: {book.genres}")
        self.detail_pages.setText(f"Сторінок: {book.page_count}")
        self.detail_desc.setText(book.description if book.description else "Опис відсутній.")
        self.detail_notes.setText(notes_text)

        self.detail_rating.blockSignals(True)
        self.detail_rating.setCurrentIndex(getattr(book, 'rating', 0))
        self.detail_rating.blockSignals(False)

        self.set_cover_image(book, self.detail_cover)

        if book.grid_row >= 0 and book.grid_col >= 0:
            self.detail_remove_btn.setVisible(True)
            self.detail_remove_btn.setText("Зняти з полиці")
        else:
            self.detail_remove_btn.setVisible(False)

    def update_dashboard(self, book):
        if book:
            self.title_lbl.setText(f"<b>{book.title}</b>")
            self.author_lbl.setText(f"Автор: {book.authors}")
            self.progress_lbl.setText(
                f"Прочитано: {book.current_page} / {book.page_count} ({book.page_progress_percent}%)")

            self.set_cover_image(book, self.current_cover)

            self.page_input.setEnabled(True)
            self.notes_input.setEnabled(True)
            self.update_progress_btn.setEnabled(True)
            self.show_notes_btn.setEnabled(True)
            self.save_quick_notes_btn.setEnabled(True)
        else:
            self.title_lbl.setText("<b>Книга не обрана</b>")
            self.author_lbl.setText("")
            self.progress_lbl.setText("")
            self.current_cover.clear()

            self.page_input.setEnabled(False)
            self.notes_input.setEnabled(False)
            self.update_progress_btn.setEnabled(False)
            self.show_notes_btn.setEnabled(False)
            self.save_quick_notes_btn.setEnabled(False)

    def render_unread_list(self, active_books):
        self.unread_list.clear()
        for book in active_books:
            status = "[Нова]" if book.current_page == 0 else f"[{book.page_progress_percent}%]"
            item = QListWidgetItem(f"{status} {book.title}\n{book.authors}")
            self.set_cover_image(book, item)
            item.setData(Qt.ItemDataRole.UserRole, book)
            self.unread_list.addItem(item)

    def render_bookshelf(self, shelf, books, show_stars, on_click_callback):
        if not shelf:
            return

        if shelf.bg_image_path:
            bg_path = shelf.bg_image_path
        else:
            bg_path = str(get_resource_path("views/background/shelf_bg.png"))

        if hasattr(self, 'grid_widget'):
            self.grid_widget.set_background(bg_path)
            self.grid_widget.set_shelf_data(shelf, books, show_stars, on_click_callback)

    def render_books_list(self, filtered_books):
        self.all_books_list.clear()
        for book in filtered_books:
            status = "На полиці" if book.grid_row >= 0 and book.grid_col >= 0 else "В списку"
            stars = "★" * getattr(book, 'rating', 0) if getattr(book, 'rating', 0) > 0 else "Не оцінено"
            item = QListWidgetItem(f"{book.title} — {book.authors}\n[{status}] | Рейтинг: {stars}")
            self.set_cover_image(book, item)
            item.setData(Qt.ItemDataRole.UserRole, book)
            self.all_books_list.addItem(item)

    def show_queue_context_menu(self, pos):
        item = self.unread_list.itemAt(pos)
        if not item: return
        menu = QMenu(self)
        archive_action = menu.addAction("Архівувати (Прибрати з черги)")
        action = menu.exec(self.unread_list.mapToGlobal(pos))
        if action == archive_action:
            book = item.data(Qt.ItemDataRole.UserRole)
            if hasattr(self, 'controller') and self.controller:
                self.controller.archive_book_from_queue(book)

    def create_search_results_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)

        header = QHBoxLayout()
        self.search_back_btn = QPushButton("← Назад до головної")
        self.search_back_btn.setFixedSize(180, 35)
        self.search_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_back_btn.setStyleSheet(f"background-color: {BG_CARD}; color: {TEXT_MAIN}; border-radius: 5px;")
        self.search_back_btn.clicked.connect(lambda: self.stack.setCurrentIndex(1))

        header.addWidget(self.search_back_btn)
        header.addStretch()
        layout.addLayout(header)

        layout.addWidget(QLabel("<h2>Результати пошуку</h2>"))
        self.search_results_list = QListWidget()
        self.search_results_list.setStyleSheet(f"""
            QListWidget {{ background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 5px; }}
            QListWidget::item {{ padding: 10px; border-bottom: 1px solid #544434; }}
            QListWidget::item:selected {{ background-color: {ACCENT}; }}
        """)
        layout.addWidget(self.search_results_list)

        self.add_selected_btn = QPushButton("Додати обрану книгу")
        self.add_selected_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_selected_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: white; padding: 10px; font-weight: bold; border-radius: 5px;")
        layout.addWidget(self.add_selected_btn)
        page.setLayout(layout)
        return page

    def create_login_page(self):
        page = QWidget()
        layout = QVBoxLayout()

        frame = QFrame()
        frame.setStyleSheet(
            f"QFrame {{ background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #544434; }}")
        frame.setFixedSize(360, 380)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 150))
        shadow.setOffset(0, 5)
        frame.setGraphicsEffect(shadow)

        form_layout = QVBoxLayout()
        form_layout.setContentsMargins(30, 40, 30, 40)
        form_layout.setSpacing(15)

        title = QLabel("Авторизація")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"font-size: 24px; font-weight: bold; margin-bottom: 10px; color: {TEXT_MAIN};")

        input_style = f"padding: 12px; font-size: 14px; border: 2px solid #544434; border-radius: 8px; background-color: {BG_INPUT}; color: {TEXT_MAIN};"

        self.login_username_input = QLineEdit()
        self.login_username_input.setPlaceholderText("Логін")
        self.login_username_input.setStyleSheet(input_style)

        pwd_layout = QHBoxLayout()
        pwd_layout.setSpacing(5)

        self.login_password_input = QLineEdit()
        self.login_password_input.setPlaceholderText("Пароль")
        self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_password_input.setStyleSheet(input_style)

        self.toggle_pwd_btn = QPushButton()
        self.toggle_pwd_btn.setIcon(QIcon(str(get_resource_path("views/icons/eye.svg"))))
        self.toggle_pwd_btn.setFixedSize(45, 45)
        self.toggle_pwd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_pwd_btn.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 2px solid #544434; border-radius: 8px;")
        self.toggle_pwd_btn.clicked.connect(self.toggle_password_visibility)

        pwd_layout.addWidget(self.login_password_input)
        pwd_layout.addWidget(self.toggle_pwd_btn)

        self.login_btn = QPushButton("Увійти")
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.setStyleSheet(
            f"padding: 12px; font-weight: bold; font-size: 15px; background-color: {ACCENT}; color: white; border-radius: 8px; margin-top: 10px;")

        self.register_btn = QPushButton("Створити новий акаунт")
        self.register_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.register_btn.setStyleSheet(
            f"padding: 10px; background-color: transparent; color: {TEXT_MUTED}; border: none; font-size: 13px;")

        form_layout.addWidget(title)
        form_layout.addWidget(self.login_username_input)
        form_layout.addLayout(pwd_layout)
        form_layout.addWidget(self.login_btn)
        form_layout.addWidget(self.register_btn)

        frame.setLayout(form_layout)
        layout.addWidget(frame, alignment=Qt.AlignmentFlag.AlignCenter)
        page.setLayout(layout)
        return page

    def toggle_password_visibility(self):
        if self.login_password_input.echoMode() == QLineEdit.EchoMode.Password:
            self.login_password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_pwd_btn.setIcon(QIcon(str(get_resource_path("views/icons/eye-off.svg"))))
        else:
            self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_pwd_btn.setIcon(QIcon(str(get_resource_path("views/icons/eye.svg"))))

    def create_main_app_page(self):
        page = QWidget()
        layout = QVBoxLayout()

        header = QHBoxLayout()
        self.user_lbl = QLabel("Користувач: Немає")
        self.user_lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))

        self.logout_btn = self.create_btn("Вийти", DANGER)
        self.logout_btn.setFixedWidth(100)

        header.addWidget(self.user_lbl)
        header.addStretch()
        header.addWidget(self.logout_btn)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid #544434; border-radius: 5px; top: -1px; }}
            QTabBar::tab {{ background-color: {BG_CARD}; color: {TEXT_MUTED}; padding: 10px 20px; border: 1px solid #544434; border-top-left-radius: 5px; border-top-right-radius: 5px; margin-right: 2px; }}
            QTabBar::tab:selected {{ background-color: {ACCENT}; color: white; border: none; }}
        """)

        self.tabs.addTab(self.create_dashboard_tab(), "Головна")
        self.tabs.addTab(self.create_library_tab(), "Моя полиця")
        self.tabs.addTab(self.create_all_books_list_tab(), "Всі книги")
        self.tabs.addTab(self.create_stats_tab(), "Статистика")
        layout.addWidget(self.tabs)
        page.setLayout(layout)
        return page

    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        add_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введіть назву книги або автора для пошуку...")
        self.search_input.setStyleSheet(
            f"padding: 8px; font-size: 14px; background-color: {BG_INPUT}; border: 1px solid #544434; border-radius: 5px; color: {TEXT_MAIN};")

        self.search_btn = QPushButton("Пошук")
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold;")

        add_layout.addWidget(self.search_input)
        add_layout.addWidget(self.search_btn)
        layout.addLayout(add_layout)

        layout.addSpacing(15)
        layout.addWidget(QLabel("<h2>Зараз читаю</h2>"))

        reading_frame = QFrame()
        reading_frame.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 8px; border: 1px solid #544434;")
        reading_layout = QHBoxLayout()
        reading_layout.setContentsMargins(15, 15, 15, 15)

        self.current_cover = QLabel("Книга не обрана")
        self.current_cover.setFixedSize(140, 200)
        self.current_cover.setStyleSheet("background-color: #000; border: 1px solid #555;")
        self.current_cover.setScaledContents(True)
        self.current_cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        info_layout = QVBoxLayout()
        self.title_lbl = QLabel("<b>Книга не обрана</b>")
        self.title_lbl.setFont(QFont("Arial", 16))
        self.author_lbl = QLabel("")

        self.progress_lbl = QLabel("Прочитано: 0 / 0 сторінок (0%)")
        self.progress_lbl.setStyleSheet(f"color: {ACCENT}; font-weight: bold; font-size: 14px;")

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Додайте нотатку або цитату...")
        self.notes_input.setMaximumHeight(60)
        self.notes_input.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #544434; border-radius: 5px; padding: 5px; color: {TEXT_MAIN};")

        btn_row = QHBoxLayout()
        btn_style = f"background-color: {BG_INPUT}; border: 1px solid #544434; color: {TEXT_MAIN}; padding: 8px; border-radius: 5px;"

        self.page_input = QLineEdit()
        self.page_input.setPlaceholderText("Стор.")
        self.page_input.setFixedWidth(60)
        self.page_input.setStyleSheet(btn_style)

        self.update_progress_btn = QPushButton("Оновити прогрес")
        self.update_progress_btn.setStyleSheet(btn_style)
        self.update_progress_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.show_notes_btn = QPushButton("Всі нотатки")
        self.show_notes_btn.setStyleSheet(btn_style)
        self.show_notes_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.save_quick_notes_btn = QPushButton("Зберегти нотатку")
        self.save_quick_notes_btn.setStyleSheet(btn_style)
        self.save_quick_notes_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        btn_row.addWidget(self.page_input)
        btn_row.addWidget(self.update_progress_btn)
        btn_row.addWidget(self.show_notes_btn)
        btn_row.addWidget(self.save_quick_notes_btn)
        btn_row.addStretch()

        info_layout.addWidget(self.title_lbl)
        info_layout.addWidget(self.author_lbl)
        info_layout.addWidget(self.progress_lbl)
        info_layout.addWidget(self.notes_input)
        info_layout.addLayout(btn_row)

        reading_layout.addWidget(self.current_cover)
        reading_layout.addSpacing(20)
        reading_layout.addLayout(info_layout)
        reading_frame.setLayout(reading_layout)

        layout.addWidget(reading_frame)

        layout.addSpacing(15)
        layout.addWidget(QLabel("<h2>В черзі (Нерозпочаті)</h2>"))
        self.unread_list = QListWidget()
        self.unread_list.setIconSize(QSize(40, 60))
        self.unread_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.unread_list.customContextMenuRequested.connect(self.show_queue_context_menu)
        self.unread_list.setStyleSheet(
            f"QListWidget {{ background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 5px; font-size: 14px; padding: 5px; }} QListWidget::item:selected {{ background-color: {ACCENT}; border-radius: 3px; }}")
        layout.addWidget(self.unread_list)

        tab.setLayout(layout)
        return tab

    def create_library_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(10, 10, 20, 10)

        self.select_shelf_btn = QPushButton("Полиця: Не обрано ▼")
        self.select_shelf_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_shelf_btn.setStyleSheet(
            f"background-color: {BG_CARD}; color: {TEXT_MAIN}; border: 1px solid #544434; border-radius: 5px; padding: 6px 15px; font-weight: bold;")
        top_bar.addWidget(self.select_shelf_btn)

        top_bar.addStretch()
        self.shelf_settings_btn = QPushButton("Налаштування")
        self.shelf_settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.shelf_settings_btn.setStyleSheet(
            f"background-color: {BG_CARD}; color: {TEXT_MAIN}; border: 1px solid #544434; border-radius: 5px; padding: 6px 12px; font-weight: bold;")
        top_bar.addWidget(self.shelf_settings_btn)
        layout.addLayout(top_bar)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("QScrollArea { border: none; }")
        viewport = scroll_area.viewport()
        if viewport is not None:
            viewport.setStyleSheet(f"background-color: {BG_MAIN};")

        self.grid_widget = ShelfWidget(self)
        scroll_area.setWidget(self.grid_widget)

        layout.addWidget(scroll_area)
        tab.setLayout(layout)
        return tab

    def create_details_page(self):
        page = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)

        self.detail_back_btn = QPushButton("← Назад до списку")
        self.detail_back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_back_btn.setFixedSize(180, 35)
        self.detail_back_btn.setStyleSheet(
            f"font-weight: bold; background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 4px; color: {TEXT_MAIN};")
        self.detail_back_btn.clicked.connect(self.go_back)
        layout.addWidget(self.detail_back_btn)
        layout.addSpacing(15)

        header_layout = QHBoxLayout()

        self.detail_cover = QLabel("Немає обкладинки")
        self.detail_cover.setFixedSize(160, 240)
        self.detail_cover.setScaledContents(True)
        self.detail_cover.setStyleSheet("background-color: #000; border: 1px solid #555;")

        info_layout = QVBoxLayout()
        self.detail_title = QLabel("Назва книги")
        self.detail_title.setFont(QFont("Arial", 22, QFont.Weight.Bold))
        self.detail_title.setWordWrap(True)

        self.detail_author = QLabel("Автор: Невідомо")
        self.detail_author.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 14px;")
        self.detail_publisher = QLabel("Видавництво: Невідомо")
        self.detail_publisher.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        self.detail_year = QLabel("Рік видання: N/A")
        self.detail_year.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        self.detail_isbn = QLabel("ISBN: N/A")
        self.detail_isbn.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        self.detail_genres = QLabel("Жанри: Немає")
        self.detail_genres.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 12px;")
        self.detail_pages = QLabel("Сторінок: 0")
        self.detail_pages.setFont(QFont("Arial", 12))

        rating_layout = QHBoxLayout()
        rating_layout.addWidget(QLabel("<b>Моя оцінка:</b>"))
        self.detail_rating = QComboBox()
        self.detail_rating.addItems(["Без оцінки", "★ (1)", "★★ (2)", "★★★ (3)", "★★★★ (4)", "★★★★★ (5)"])
        self.detail_rating.setStyleSheet(
            f"background-color: {BG_INPUT}; color: {WARNING}; border: 1px solid #544434; border-radius: 4px; padding: 4px;")
        rating_layout.addWidget(self.detail_rating)
        rating_layout.addStretch()

        info_layout.addWidget(self.detail_title)
        info_layout.addWidget(self.detail_author)
        info_layout.addWidget(self.detail_publisher)
        info_layout.addWidget(self.detail_year)
        info_layout.addWidget(self.detail_isbn)
        info_layout.addWidget(self.detail_genres)
        info_layout.addWidget(self.detail_pages)
        info_layout.addLayout(rating_layout)
        info_layout.addStretch()

        header_layout.addWidget(self.detail_cover)
        header_layout.addSpacing(20)
        header_layout.addLayout(info_layout)
        layout.addLayout(header_layout)
        layout.addSpacing(20)

        self.details_tabs = QTabWidget()
        self.details_tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid #544434; border-radius: 5px; }}
            QTabBar::tab {{ background-color: {BG_CARD}; color: {TEXT_MUTED}; padding: 8px 15px; border: 1px solid #544434; }}
            QTabBar::tab:selected {{ background-color: {ACCENT}; color: white; }}
        """)

        self.detail_desc = QTextEdit()
        self.detail_desc.setReadOnly(True)
        self.detail_desc.setStyleSheet(
            f"font-size: 14px; padding: 10px; background-color: {BG_INPUT}; border: none; color: {TEXT_MAIN};")
        self.details_tabs.addTab(self.detail_desc, "Опис книги")

        self.detail_notes = QTextEdit()
        self.detail_notes.setReadOnly(True)
        self.detail_notes.setStyleSheet(
            f"font-size: 14px; padding: 10px; background-color: {BG_INPUT}; border: none; color: {TEXT_MAIN};")
        self.details_tabs.addTab(self.detail_notes, "Збережені нотатки")

        layout.addWidget(self.details_tabs)

        btn_layout = QHBoxLayout()
        self.detail_start_btn = self.create_btn("Читати / Продовжити читання", ACCENT)
        self.detail_remove_btn = self.create_btn("Зняти з полиці", DANGER)

        btn_layout.addStretch()
        btn_layout.addWidget(self.detail_start_btn)
        btn_layout.addWidget(self.detail_remove_btn)

        layout.addLayout(btn_layout)
        page.setLayout(layout)
        return page

    def create_all_books_list_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(15, 15, 15, 15)

        tools_layout = QHBoxLayout()
        self.local_search_input = QLineEdit()
        self.local_search_input.setPlaceholderText("Пошук по списку (назва або автор)...")
        self.local_search_input.setStyleSheet(
            f"padding: 8px; background-color: {BG_INPUT}; border: 1px solid #544434; border-radius: 5px; color: {TEXT_MAIN};")
        tools_layout.addWidget(self.local_search_input)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Назва (А-Я)", "Назва (Я-А)",
            "Рейтинг (Найкращі)", "Рейтинг (Найгірші)",
            "Сторінки (Найбільші)", "Сторінки (Найменші)",
            "Прогрес (Найбільший)", "Прогрес (Найменший)"
        ])
        self.sort_combo.setStyleSheet(
            f"background-color: {BG_INPUT}; color: {TEXT_MAIN}; border: 1px solid #544434; border-radius: 5px; padding: 6px;")
        tools_layout.addWidget(self.sort_combo)

        layout.addLayout(tools_layout)

        self.all_books_list = QListWidget()
        self.all_books_list.setIconSize(QSize(50, 75))
        self.all_books_list.setStyleSheet(f"""
            QListWidget {{ background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 5px; font-size: 14px; padding: 5px; }}
            QListWidget::item {{ padding: 10px; border-bottom: 1px solid #544434; }}
            QListWidget::item:selected {{ background-color: {ACCENT}; border-radius: 3px; }}
        """)
        layout.addWidget(self.all_books_list)

        actions_layout = QHBoxLayout()
        self.add_to_shelf_btn = self.create_btn("Поставити на полицю", ACCENT)
        self.delete_btn = self.create_btn("Видалити з бібліотеки", DANGER)

        actions_layout.addWidget(self.add_to_shelf_btn)
        actions_layout.addWidget(self.delete_btn)

        layout.addLayout(actions_layout)
        tab.setLayout(layout)
        return tab

    def create_stats_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(20)

        title = QLabel("<h2>Загальна статистика бібліотеки</h2>")
        layout.addWidget(title)

        stats_grid = QGridLayout()
        stats_grid.setSpacing(15)
        card_style = f"background-color: {BG_CARD}; border: 1px solid #544434; border-radius: 8px; padding: 15px;"

        self.card_total_books = QFrame()
        self.card_total_books.setStyleSheet(card_style)
        l1 = QVBoxLayout(self.card_total_books)
        l1.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Книг в бібліотеці:</b>"))
        self.lbl_stat_total_books = QLabel("0")
        self.lbl_stat_total_books.setStyleSheet("font-size: 28px; font-weight: bold; color: #3B82F6;")
        l1.addWidget(self.lbl_stat_total_books)
        stats_grid.addWidget(self.card_total_books, 0, 0)

        self.card_total_pages = QFrame()
        self.card_total_pages.setStyleSheet(card_style)
        l2 = QVBoxLayout(self.card_total_pages)
        l2.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Прочитано сторінок:</b>"))
        self.lbl_stat_total_pages = QLabel("0")
        self.lbl_stat_total_pages.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {SUCCESS};")
        l2.addWidget(self.lbl_stat_total_pages)
        stats_grid.addWidget(self.card_total_pages, 0, 1)

        self.card_finished_books = QFrame()
        self.card_finished_books.setStyleSheet(card_style)
        l3 = QVBoxLayout(self.card_finished_books)
        l3.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Повністю прочитано:</b>"))
        self.lbl_stat_finished_books = QLabel("0")
        self.lbl_stat_finished_books.setStyleSheet(f"font-size: 28px; font-weight: bold; color: {WARNING};")
        l3.addWidget(self.lbl_stat_finished_books)
        stats_grid.addWidget(self.card_finished_books, 1, 0)

        self.card_days_read = QFrame()
        self.card_days_read.setStyleSheet(card_style)
        l4 = QVBoxLayout(self.card_days_read)
        l4.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Днів читання:</b>"))
        self.lbl_stat_days_read = QLabel("0")
        self.lbl_stat_days_read.setStyleSheet("font-size: 28px; font-weight: bold; color: #A855F7;")
        l4.addWidget(self.lbl_stat_days_read)
        stats_grid.addWidget(self.card_days_read, 1, 1)

        layout.addLayout(stats_grid)

        self.refresh_stats_btn = QPushButton("Оновити статистику")
        self.refresh_stats_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.refresh_stats_btn.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #544434; color: {TEXT_MAIN}; padding: 10px; border-radius: 5px;")
        layout.addWidget(self.refresh_stats_btn)

        layout.addSpacing(10)

        backup_layout = QHBoxLayout()
        self.export_btn = self.create_btn("Експортувати базу (.db)", SUCCESS)
        self.import_btn = self.create_btn("Імпортувати базу (замінити поточну)", WARNING)

        backup_layout.addWidget(self.export_btn)
        backup_layout.addWidget(self.import_btn)

        layout.addStretch()
        tab.setLayout(layout)
        return tab

    def ask_create_shelf(self):
        return self.shelf_overlay.show_create_shelf() if hasattr(self, 'shelf_overlay') else None

    def set_current_shelf_title(self, shelf_name):
        if hasattr(self, 'select_shelf_btn'):
            self.select_shelf_btn.setText(f"Полиця: {shelf_name} ▼")

    @staticmethod
    def set_cover_image(book, target_widget):
        if FileService.file_exists(book.local_cover_path):
            if isinstance(target_widget, QLabel):
                target_widget.setPixmap(QPixmap(book.local_cover_path))
            elif isinstance(target_widget, QListWidgetItem):
                target_widget.setIcon(QIcon(book.local_cover_path))
        else:
            if isinstance(target_widget, QLabel):
                target_widget.clear()
                target_widget.setText("Немає фото")

    def ask_select_shelf(self, shelves, title="Оберіть бажану полицю", create_cb=None, delete_cb=None):
        return self.select_shelf_overlay.show_select_shelf(shelves, title, create_cb, delete_cb)
