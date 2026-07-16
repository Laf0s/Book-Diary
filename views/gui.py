from PyQt6.QtWidgets import (QMainWindow, QWidget, QLineEdit, QListWidget,
                             QLabel, QTabWidget, QStackedWidget,
                             QScrollArea, QTextEdit, QComboBox,
                             QGraphicsDropShadowEffect, QGridLayout, QFileDialog, QListWidgetItem,
                             QVBoxLayout, QFrame, QHBoxLayout, QPushButton, QMenu)
from PyQt6.QtGui import QFont, QColor, QIcon, QPixmap
from PyQt6.QtCore import QSize, QTimer, Qt, QEventLoop
from views.cards import DraggableBookCard
from constants import GRID_START_X, GRID_START_Y, GRID_CELL_WIDTH, GRID_CELL_HEIGHT
from utils.utils import FileService

BG_MAIN = "#0B1120"  # Глибокий темний фон додатка
BG_CARD = "#1E293B"  # Світліший темний для карток та віджетів
BG_INPUT = "#0F172A"  # Фон полів введення
TEXT_MAIN = "#F8FAFC"  # Головний білий текст
TEXT_MUTED = "#94A3B8"  # Сірий приглушений текст
ACCENT = "#3B82F6"  # Синій колір акцентів та кнопок
ACCENT_HOVER = "#2563EB"  # Темніший синій для ефекту наведення миші

class ToastOverlay(QLabel):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setWordWrap(True)
        self.hide()
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.hide)

    def show_message(self, text, msg_type="error", duration=3000):
        self.setText(text)
        bg_color = "#ef4444" if msg_type == "error" else "#22c55e" if msg_type == "success" else "#3b82f6"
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


class ActionOverlay(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.result = False
        if parent is not None:
            self.setFixedSize(parent.size())
        self.setStyleSheet("background-color: rgba(0, 0, 0, 0.7);")
        self.hide()

        self.card = QFrame(self)
        self.card.setStyleSheet("background-color: #1e293b; border-radius: 12px; border: 1px solid #334155;")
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
            f"background-color: #475569; color: white; padding: 10px; border-radius: 6px; font-weight: bold;")

        self.yes_btn = QPushButton("Підтвердити")
        self.yes_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.yes_btn.setStyleSheet(
            f"background-color: #ef4444; color: white; padding: 10px; border-radius: 6px; font-weight: bold;")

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


class NotesOverlay(QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        if parent is not None:
            self.setFixedSize(parent.size())
        self.setStyleSheet("background-color: rgba(0, 0, 0, 0.7);")
        self.hide()

        card = QFrame(self)
        card.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #334155;")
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


class BookDiaryWindow(QMainWindow):

    def __init__(self):
        super().__init__()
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
        self.toggle_stars_btn = None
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

    @staticmethod
    def _create_stat_card(title, color):
        card = QFrame()
        card.setStyleSheet(
            f"background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 8px; padding: 15px;")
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
    def _create_action_btn(text, bg_color):
        btn = QPushButton(text)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"background-color: {bg_color}; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold; border: none;")
        return btn

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'toast') and self.toast.isVisible():
            self.toast.move((self.width() - self.toast.width()) // 2, self.height() - self.toast.height() - 40)
        if hasattr(self, 'confirm_overlay'): self.confirm_overlay.setFixedSize(self.size())
        if hasattr(self, 'notes_overlay'): self.notes_overlay.setFixedSize(self.size())

    def connect_signals(self, **kwargs):
        self.login_btn.clicked.connect(kwargs['login'])
        self.register_btn.clicked.connect(kwargs['register'])
        self.logout_btn.clicked.connect(kwargs['logout'])
        self.search_btn.clicked.connect(kwargs['search'])

        self.update_progress_btn.clicked.connect(kwargs['update_progress'])
        self.show_notes_btn.clicked.connect(kwargs['show_notes'])
        self.save_quick_notes_btn.clicked.connect(kwargs['save_notes'])

        self.toggle_stars_btn.clicked.connect(kwargs['toggle_stars'])
        self.add_to_shelf_btn.clicked.connect(kwargs['add_to_shelf'])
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
            cover_lbl.setStyleSheet(f"background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 4px;")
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
                f"<span style='font-size: 12px; color: #64748B;'>Рік: {year} &nbsp;|&nbsp; Сторінок: {pages}</span>")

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

        if FileService.file_exists(book.local_cover_path):
            self.detail_cover.setPixmap(QPixmap(book.local_cover_path))
        else:
            self.detail_cover.setText("Немає обкладинки")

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

            if FileService.file_exists(book.local_cover_path):
                self.current_cover.setPixmap(QPixmap(book.local_cover_path))
            else:
                self.current_cover.clear()
                self.current_cover.setText("?")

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
            if FileService.file_exists(book.local_cover_path):
                item.setIcon(QIcon(book.local_cover_path))
            item.setData(Qt.ItemDataRole.UserRole, book)
            self.unread_list.addItem(item)

    def render_bookshelf(self, all_books, show_stars, open_details_callback):
        if hasattr(self, 'grid_widget') and self.grid_widget:
            for child in self.grid_widget.findChildren(QWidget):
                child.deleteLater()

        for book in all_books:
            if book.grid_row >= 0 and book.grid_col >= 0:
                card = DraggableBookCard(book, show_stars)
                card.cover.clicked.connect(lambda bk=book: open_details_callback(bk))
                card.setParent(self.grid_widget)
                pixel_x = GRID_START_X + (book.grid_col * GRID_CELL_WIDTH)
                pixel_y = GRID_START_Y + (book.grid_row * GRID_CELL_HEIGHT)
                card.move(pixel_x, pixel_y)
                card.show()

    def render_books_list(self, filtered_books):
        self.all_books_list.clear()
        for book in filtered_books:
            status = "На полиці" if book.grid_row >= 0 and book.grid_col >= 0 else "В списку"
            stars = "★" * getattr(book, 'rating', 0) if getattr(book, 'rating', 0) > 0 else "Не оцінено"
            item = QListWidgetItem(f"{book.title} — {book.authors}\n[{status}] | Рейтинг: {stars}")
            if FileService.file_exists(book.local_cover_path):
                item.setIcon(QIcon(book.local_cover_path))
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
            QListWidget {{ background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 5px; }}
            QListWidget::item {{ padding: 10px; border-bottom: 1px solid #334155; }}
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
            f"QFrame {{ background-color: {BG_CARD}; border-radius: 12px; border: 1px solid #334155; }}")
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

        input_style = f"padding: 12px; font-size: 14px; border: 2px solid #334155; border-radius: 8px; background-color: {BG_INPUT}; color: {TEXT_MAIN};"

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
        self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye.svg"))
        self.toggle_pwd_btn.setFixedSize(45, 45)
        self.toggle_pwd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_pwd_btn.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 2px solid #334155; border-radius: 8px;")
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
            self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye-off.svg"))
        else:
            self.login_password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye.svg"))

    def create_main_app_page(self):
        page = QWidget()
        layout = QVBoxLayout()

        header = QHBoxLayout()
        self.user_lbl = QLabel("Користувач: Немає")
        self.user_lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))

        self.logout_btn = QPushButton("Вийти")
        self.logout_btn.setFixedWidth(100)
        self.logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logout_btn.setStyleSheet(
            "padding: 5px; background-color: #EF4444; color: white; border-radius: 4px; border: none;")

        header.addWidget(self.user_lbl)
        header.addStretch()
        header.addWidget(self.logout_btn)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid #334155; border-radius: 5px; top: -1px; }}
            QTabBar::tab {{ background-color: {BG_CARD}; color: {TEXT_MUTED}; padding: 10px 20px; border: 1px solid #334155; border-top-left-radius: 5px; border-top-right-radius: 5px; margin-right: 2px; }}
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
            f"padding: 8px; font-size: 14px; background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; color: {TEXT_MAIN};")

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
        reading_frame.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 8px; border: 1px solid #334155;")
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
            f"background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; padding: 5px; color: {TEXT_MAIN};")

        btn_row = QHBoxLayout()
        btn_style = f"background-color: {BG_INPUT}; border: 1px solid #334155; color: {TEXT_MAIN}; padding: 8px; border-radius: 5px;"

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
            f"QListWidget {{ background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 5px; font-size: 14px; padding: 5px; }} QListWidget::item:selected {{ background-color: {ACCENT}; border-radius: 3px; }}")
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
        top_bar.addStretch()
        self.toggle_stars_btn = QPushButton("Показати оцінки")
        self.toggle_stars_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_stars_btn.setStyleSheet(
            f"background-color: {BG_CARD}; color: {TEXT_MAIN}; border: 1px solid #334155; border-radius: 5px; padding: 6px 15px; font-weight: bold;")
        top_bar.addWidget(self.toggle_stars_btn)
        layout.addLayout(top_bar)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("QScrollArea { border: none; background-color: transparent; }")

        bg_container = QWidget()
        bg_container.setStyleSheet(
            f"background-color: {BG_MAIN}; background-image: url('views/background/shelf_bg.png'); background-repeat: repeat; border: none;")

        self.grid_widget = ShelfWidget(self)
        self.grid_widget.setFixedSize(1000, 2000)
        self.grid_widget.setStyleSheet("background: transparent; border: none;")

        bg_layout = QVBoxLayout(bg_container)
        bg_layout.setContentsMargins(0, 0, 0, 0)
        bg_layout.addWidget(self.grid_widget)

        scroll_area.setWidget(bg_container)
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
            f"font-weight: bold; background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 4px; color: {TEXT_MAIN};")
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
            f"background-color: {BG_INPUT}; color: #F59E0B; border: 1px solid #334155; border-radius: 4px; padding: 4px;")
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
            QTabWidget::pane {{ border: 1px solid #334155; border-radius: 5px; }}
            QTabBar::tab {{ background-color: {BG_CARD}; color: {TEXT_MUTED}; padding: 8px 15px; border: 1px solid #334155; }}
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
        self.detail_start_btn = QPushButton("Почати / Продовжити читання")
        self.detail_start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_start_btn.setStyleSheet(
            f"padding: 10px 20px; background-color: {ACCENT}; color: white; font-weight: bold; border-radius: 5px; border: none;")

        self.detail_remove_btn = QPushButton("Зняти з полиці")
        self.detail_remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_remove_btn.setStyleSheet(
            "padding: 10px 20px; background-color: #EF4444; color: white; font-weight: bold; border-radius: 5px; border: none;")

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
            f"padding: 8px; background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; color: {TEXT_MAIN};")
        tools_layout.addWidget(self.local_search_input)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems([
            "Назва (А-Я)", "Назва (Я-А)",
            "Рейтинг (Найкращі)", "Рейтинг (Найгірші)",
            "Сторінки (Найбільші)", "Сторінки (Найменші)",
            "Прогрес (Найбільший)", "Прогрес (Найменший)"
        ])
        self.sort_combo.setStyleSheet(
            f"background-color: {BG_INPUT}; color: {TEXT_MAIN}; border: 1px solid #334155; border-radius: 5px; padding: 6px;")
        tools_layout.addWidget(self.sort_combo)

        layout.addLayout(tools_layout)

        self.all_books_list = QListWidget()
        self.all_books_list.setIconSize(QSize(50, 75))
        self.all_books_list.setStyleSheet(f"""
            QListWidget {{ background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 5px; font-size: 14px; padding: 5px; }}
            QListWidget::item {{ padding: 10px; border-bottom: 1px solid #334155; }}
            QListWidget::item:selected {{ background-color: {ACCENT}; border-radius: 3px; }}
        """)
        layout.addWidget(self.all_books_list)

        actions_layout = QHBoxLayout()
        self.add_to_shelf_btn = QPushButton("Поставити на полицю")
        self.add_to_shelf_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_to_shelf_btn.setStyleSheet(
            f"background-color: {ACCENT}; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold; border: none;")

        self.delete_btn = QPushButton("Видалити з бібліотеки")
        self.delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_btn.setStyleSheet(
            "background-color: #EF4444; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold; border: none;")

        actions_layout.addWidget(self.add_to_shelf_btn)
        actions_layout.addWidget(self.delete_btn)
        actions_layout.addStretch()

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
        card_style = f"background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 8px; padding: 15px;"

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
        self.lbl_stat_total_pages.setStyleSheet("font-size: 28px; font-weight: bold; color: #10B981;")
        l2.addWidget(self.lbl_stat_total_pages)
        stats_grid.addWidget(self.card_total_pages, 0, 1)

        self.card_finished_books = QFrame()
        self.card_finished_books.setStyleSheet(card_style)
        l3 = QVBoxLayout(self.card_finished_books)
        l3.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Повністю прочитано:</b>"))
        self.lbl_stat_finished_books = QLabel("0")
        self.lbl_stat_finished_books.setStyleSheet("font-size: 28px; font-weight: bold; color: #F59E0B;")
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
            f"background-color: {BG_INPUT}; border: 1px solid #334155; color: {TEXT_MAIN}; padding: 10px; border-radius: 5px;")
        layout.addWidget(self.refresh_stats_btn)

        layout.addSpacing(10)

        backup_layout = QHBoxLayout()
        self.export_btn = QPushButton("Експорт бази (.db)")
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.setStyleSheet(
            "background-color: #10B981; color: white; padding: 10px; font-weight: bold; border-radius: 5px; border: none;")

        self.import_btn = QPushButton("Імпорт бази (Заміна поточної)")
        self.import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_btn.setStyleSheet(
            "background-color: #F59E0B; color: white; padding: 10px; font-weight: bold; border-radius: 5px; border: none;")

        backup_layout.addWidget(self.export_btn)
        backup_layout.addWidget(self.import_btn)
        layout.addLayout(backup_layout)

        layout.addStretch()
        tab.setLayout(layout)
        return tab
