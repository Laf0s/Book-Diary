from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLineEdit, QListWidget,
                             QLabel, QTabWidget, QStackedWidget,
                             QScrollArea, QFrame, QTextEdit, QDialog, QComboBox,
                             QGraphicsDropShadowEffect, QGridLayout)
from PyQt6.QtGui import QFont, QIcon, QColor
from PyQt6.QtCore import Qt, QSize

BG_MAIN = "#0B1120"  # Глибокий темний фон додатка
BG_CARD = "#1E293B"  # Світліший темний для карток та віджетів
BG_INPUT = "#0F172A"  # Фон полів введення
TEXT_MAIN = "#F8FAFC"  # Головний білий текст
TEXT_MUTED = "#94A3B8"  # Сірий приглушений текст
ACCENT = "#3B82F6"  # Синій колір акцентів та кнопок
ACCENT_HOVER = "#2563EB"  # Темніший синій для ефекту наведення миші


class SearchResultDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Результати пошуку")
        self.setFixedSize(600, 500)
        self.setStyleSheet(f"background-color: {BG_MAIN}; color: {TEXT_MAIN};")

        layout = QVBoxLayout()
        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(60, 90))
        self.list_widget.setStyleSheet(f"""
            QListWidget {{
                background-color: {BG_CARD};
                border: 1px solid #334155;
                border-radius: 5px;
                padding: 5px;
            }}
            QListWidget::item:selected {{
                background-color: {ACCENT};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(self.list_widget)

        self.select_btn = QPushButton("Обрати та додати книгу")
        self.select_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.select_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {ACCENT}; color: white;
                border-radius: 5px; padding: 10px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
        """)
        layout.addWidget(self.select_btn)
        self.setLayout(layout)


class NotesDialog(QDialog):

    def __init__(self, title, notes_text, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Нотатки: {title}")
        self.setFixedSize(400, 400)
        self.setStyleSheet(f"background-color: {BG_MAIN}; color: {TEXT_MAIN};")

        layout = QVBoxLayout()
        self.text_area = QTextEdit()
        self.text_area.setReadOnly(True)
        self.text_area.setText(notes_text if notes_text else "Нотаток ще немає.")
        self.text_area.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; padding: 10px;"
        )

        btn = QPushButton("Закрити")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{ background-color: {BG_CARD}; border: 1px solid #334155; padding: 8px; border-radius: 5px; color: {TEXT_MAIN}; }}
            QPushButton:hover {{ background-color: #334155; }}
        """)
        btn.clicked.connect(self.accept)

        layout.addWidget(self.text_area)
        layout.addWidget(btn)
        self.setLayout(layout)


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
        self.setWindowTitle("Щоденник Читача")
        self.resize(1100, 750)
        self.setStyleSheet(f"background-color: {BG_MAIN}; color: {TEXT_MAIN};")

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.login_page = self.create_login_page()
        self.main_app_page = self.create_main_app_page()
        self.details_page = self.create_details_page()

        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.main_app_page)
        self.stack.addWidget(self.details_page)

    def create_login_page(self):
        page = QWidget()
        layout = QVBoxLayout()

        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD}; 
                border-radius: 12px;
                border: 1px solid #334155;
            }}
        """)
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

        input_style = f"""
            QLineEdit {{
                padding: 12px; font-size: 14px; 
                border: 2px solid #334155; border-radius: 8px; 
                background-color: {BG_INPUT}; color: {TEXT_MAIN};
            }}
            QLineEdit:focus {{ border: 2px solid {ACCENT}; }}
        """

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Логін")
        self.username_input.setStyleSheet(input_style)

        pwd_layout = QHBoxLayout()
        pwd_layout.setSpacing(5)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setStyleSheet(input_style)

        self.toggle_pwd_btn = QPushButton()
        self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye.svg"))
        self.toggle_pwd_btn.setFixedSize(45, 45)
        self.toggle_pwd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_pwd_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {BG_INPUT}; border: 2px solid #334155;
                border-radius: 8px; font-size: 16px; color: {TEXT_MAIN};
            }}
            QPushButton:hover {{ background-color: #334155; }}
        """)
        self.toggle_pwd_btn.clicked.connect(self.toggle_password_visibility)

        pwd_layout.addWidget(self.password_input)
        pwd_layout.addWidget(self.toggle_pwd_btn)

        self.login_btn = QPushButton("Увійти")
        self.login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.login_btn.setStyleSheet(f"""
            QPushButton {{
                padding: 12px; font-weight: bold; font-size: 15px;
                background-color: {ACCENT}; color: white; 
                border-radius: 8px; border: none; margin-top: 10px;
            }}
            QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
        """)

        self.register_btn = QPushButton("Створити новий акаунт")
        self.register_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.register_btn.setStyleSheet(f"""
            QPushButton {{
                padding: 10px; background-color: transparent; 
                color: {TEXT_MUTED}; border: none; font-size: 13px;
            }}
            QPushButton:hover {{ color: {ACCENT}; text-decoration: underline; }}
        """)

        form_layout.addWidget(title)
        form_layout.addWidget(self.username_input)
        form_layout.addLayout(pwd_layout)
        form_layout.addWidget(self.login_btn)
        form_layout.addWidget(self.register_btn)

        frame.setLayout(form_layout)
        layout.addWidget(frame, alignment=Qt.AlignmentFlag.AlignCenter)
        page.setLayout(layout)
        return page

    def toggle_password_visibility(self):
        if self.password_input.echoMode() == QLineEdit.EchoMode.Password:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye-off.svg"))
        else:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_pwd_btn.setIcon(QIcon("views/icons/eye.svg"))

    def create_main_app_page(self):
        page = QWidget()
        layout = QVBoxLayout()

        header = QHBoxLayout()
        self.user_lbl = QLabel("Користувач: Гість")
        self.user_lbl.setFont(QFont("Arial", 12, QFont.Weight.Bold))

        self.logout_btn = QPushButton("Вийти")
        self.logout_btn.setFixedWidth(100)
        self.logout_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logout_btn.setStyleSheet("""
            QPushButton {
                padding: 5px; background-color: #EF4444; color: white; border-radius: 4px; border: none;
            }
            QPushButton:hover { background-color: #DC2626; }
        """)

        header.addWidget(self.user_lbl)
        header.addStretch()
        header.addWidget(self.logout_btn)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid #334155; border-radius: 5px; top: -1px; }}
            QTabBar::tab {{
                background-color: {BG_CARD}; color: {TEXT_MUTED};
                padding: 10px 20px; border: 1px solid #334155;
                border-top-left-radius: 5px; border-top-right-radius: 5px; margin-right: 2px;
            }}
            QTabBar::tab:selected {{ background-color: {ACCENT}; color: white; border: none; }}
        """)

        self.tabs.addTab(self.create_dashboard_tab(), "Головна")
        self.tabs.addTab(self.create_library_tab(), "Моя Полиця")
        self.tabs.addTab(self.create_all_books_list_tab(), "Всі Книги")
        self.tabs.addTab(self.create_stats_tab(), "Статистика")
        layout.addWidget(self.tabs)

        page.setLayout(layout)
        return page

    def create_dashboard_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        add_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Введіть назву книги чи автора для пошуку...")
        self.search_input.setStyleSheet(
            f"padding: 8px; font-size: 14px; background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; color: {TEXT_MAIN};")

        self.search_btn = QPushButton("Пошук")
        self.search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.search_btn.setStyleSheet(f"""
            QPushButton {{ background-color: {ACCENT}; color: white; border-radius: 5px; padding: 8px 15px; font-weight: bold; }}
            QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
        """)

        add_layout.addWidget(self.search_input)
        add_layout.addWidget(self.search_btn)
        layout.addLayout(add_layout)

        layout.addSpacing(15)
        layout.addWidget(QLabel("<h2>Зараз читаю</h2>"))

        reading_frame = QFrame()
        reading_frame.setStyleSheet(f"background-color: {BG_CARD}; border-radius: 8px; border: 1px solid #334155;")
        reading_layout = QHBoxLayout()
        reading_layout.setContentsMargins(15, 15, 15, 15)

        self.current_cover = QLabel("Немає обкладинки")
        self.current_cover.setFixedSize(140, 200)
        self.current_cover.setStyleSheet("background-color: #000; border: 1px solid #555;")
        self.current_cover.setScaledContents(True)
        self.current_cover.setAlignment(Qt.AlignmentFlag.AlignCenter)

        info_layout = QVBoxLayout()
        self.title_lbl = QLabel("<b>Книга не обрана</b>")
        self.title_lbl.setFont(QFont("Arial", 16))
        self.author_lbl = QLabel("")

        self.progress_lbl = QLabel("Прогрес: 0 / 0 сторінок (0%)")
        self.progress_lbl.setStyleSheet(f"color: {ACCENT}; font-weight: bold; font-size: 14px;")

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText("Додати нову нотатку до книги...")
        self.notes_input.setMaximumHeight(60)
        self.notes_input.setStyleSheet(
            f"background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; padding: 5px; color: {TEXT_MAIN};")

        btn_row = QHBoxLayout()
        btn_style = f"""
            QPushButton {{ background-color: {BG_INPUT}; border: 1px solid #334155; color: {TEXT_MAIN}; padding: 8px; border-radius: 5px; }}
            QPushButton:hover {{ background-color: #334155; }}
            QPushButton:disabled {{ color: #555; }}
        """
        self.update_progress_btn = QPushButton("Оновити прогрес")
        self.update_progress_btn.setStyleSheet(btn_style)
        self.update_progress_btn.setEnabled(False)
        self.update_progress_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.show_notes_btn = QPushButton("Всі нотатки")
        self.show_notes_btn.setStyleSheet(btn_style)
        self.show_notes_btn.setEnabled(False)
        self.show_notes_btn.setCursor(Qt.CursorShape.PointingHandCursor)

        self.save_quick_notes_btn = QPushButton("Зберегти нотатку")
        self.save_quick_notes_btn.setStyleSheet(btn_style)
        self.save_quick_notes_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_quick_notes_btn.setEnabled(False)

        btn_row.addWidget(self.update_progress_btn)
        btn_row.addWidget(self.show_notes_btn)
        btn_row.addWidget(self.save_quick_notes_btn)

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
        layout.addWidget(QLabel("<h2>У планах (Непрочитані)</h2>"))
        self.unread_list = QListWidget()
        self.unread_list.setIconSize(QSize(40, 60))
        self.unread_list.setStyleSheet(f"""
            QListWidget {{ background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 5px; font-size: 14px; padding: 5px; }}
            QListWidget::item:selected {{ background-color: {ACCENT}; border-radius: 3px; }}
        """)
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
        self.toggle_stars_btn = QPushButton("Приховати оцінки")
        self.toggle_stars_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_stars_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {BG_CARD}; color: {TEXT_MAIN};
                border: 1px solid #334155; border-radius: 5px;
                padding: 6px 15px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: #334155; }}
        """)
        top_bar.addWidget(self.toggle_stars_btn)
        layout.addLayout(top_bar)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setStyleSheet("""
            QScrollArea { border: none; background-color: transparent; }
            QScrollBar:vertical { width: 0px; background: transparent; }
        """)

        bg_container = QWidget()
        bg_container.setStyleSheet(f"""
            background-color: {BG_MAIN};
            background-image: url('views/background/shelf_bg.png');
            background-repeat: repeat;
            background-attachment: scroll;
            border: none;
        """)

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
        self.detail_back_btn.setStyleSheet(f"""
            QPushButton {{ font-weight: bold; background-color: {BG_CARD}; border: 1px solid #334155; border-radius: 4px; color: {TEXT_MAIN}; }}
            QPushButton:hover {{ background-color: #334155; }}
        """)
        layout.addWidget(self.detail_back_btn)
        layout.addSpacing(15)

        header_layout = QHBoxLayout()

        self.detail_cover = QLabel("Обкладинка")
        self.detail_cover.setFixedSize(160, 240)
        self.detail_cover.setScaledContents(True)
        self.detail_cover.setStyleSheet("background-color: #000; border: 1px solid #555;")

        info_layout = QVBoxLayout()
        self.detail_title = QLabel("Назва книги")
        self.detail_title.setFont(QFont("Arial", 22, QFont.Weight.Bold))
        self.detail_title.setWordWrap(True)

        self.detail_author = QLabel("Автор: Невідомий")
        self.detail_author.setFont(QFont("Arial", 14))
        self.detail_author.setStyleSheet(f"color: {TEXT_MUTED};")

        self.detail_publisher = QLabel("Видавництво: Невідомо")
        self.detail_publisher.setFont(QFont("Arial", 12))
        self.detail_publisher.setStyleSheet(f"color: {TEXT_MUTED};")

        self.detail_year = QLabel("Рік видання: N/A")
        self.detail_year.setFont(QFont("Arial", 12))
        self.detail_year.setStyleSheet(f"color: {TEXT_MUTED};")

        self.detail_isbn = QLabel("ISBN: N/A")
        self.detail_isbn.setFont(QFont("Arial", 12))
        self.detail_isbn.setStyleSheet(f"color: {TEXT_MUTED};")

        self.detail_genres = QLabel("Жанри: Інше")
        self.detail_genres.setFont(QFont("Arial", 12))
        self.detail_genres.setStyleSheet(f"color: {TEXT_MUTED};")
        self.detail_genres.setWordWrap(True)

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

        details_tabs = QTabWidget()
        details_tabs.setStyleSheet(f"""
            QTabWidget::pane {{ border: 1px solid #334155; border-radius: 5px; }}
            QTabBar::tab {{ background-color: {BG_CARD}; color: {TEXT_MUTED}; padding: 8px 15px; border: 1px solid #334155; }}
            QTabBar::tab:selected {{ background-color: {ACCENT}; color: white; }}
        """)

        self.detail_desc = QTextEdit()
        self.detail_desc.setReadOnly(True)
        self.detail_desc.setStyleSheet(
            f"font-size: 14px; padding: 10px; background-color: {BG_INPUT}; border: none; color: {TEXT_MAIN};")
        details_tabs.addTab(self.detail_desc, "Опис книги")

        self.detail_notes = QTextEdit()
        self.detail_notes.setReadOnly(True)
        self.detail_notes.setStyleSheet(
            f"font-size: 14px; padding: 10px; background-color: {BG_INPUT}; border: none; color: {TEXT_MAIN};")
        details_tabs.addTab(self.detail_notes, "Історія читання")

        layout.addWidget(details_tabs)

        btn_layout = QHBoxLayout()
        self.detail_start_btn = QPushButton("Читати / Переключити статус")
        self.detail_start_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_start_btn.setStyleSheet(f"""
            QPushButton {{ padding: 10px 20px; background-color: {ACCENT}; color: white; font-weight: bold; border-radius: 5px; border: none; }}
            QPushButton:hover {{ background-color: {ACCENT_HOVER}; }}
        """)

        self.detail_remove_btn = QPushButton("Видалити книгу")
        self.detail_remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_remove_btn.setStyleSheet("""
            QPushButton { padding: 10px 20px; background-color: #EF4444; color: white; font-weight: bold; border-radius: 5px; border: none; }
            QPushButton:hover { background-color: #DC2626; }
        """)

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
        self.local_search_input.setPlaceholderText("Пошук за назвою, автором чи жанром...")
        self.local_search_input.setStyleSheet(
            f"padding: 8px; background-color: {BG_INPUT}; border: 1px solid #334155; border-radius: 5px; color: {TEXT_MAIN};")
        tools_layout.addWidget(self.local_search_input)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems(["Без сортування", "Назва (А-Я)", "Прогрес (Зростання)", "Прогрес (Спадання)"])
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
        l1.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Книг у бібліотеці:</b>"))
        self.lbl_stat_total_books = QLabel("0")
        self.lbl_stat_total_books.setStyleSheet("font-size: 28px; font-weight: bold; color: #3B82F6;")
        l1.addWidget(self.lbl_stat_total_books)
        stats_grid.addWidget(self.card_total_books, 0, 0)

        self.card_total_pages = QFrame()
        self.card_total_pages.setStyleSheet(card_style)
        l2 = QVBoxLayout(self.card_total_pages)
        l2.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Прочитано сторінок (всього):</b>"))
        self.lbl_stat_total_pages = QLabel("0")
        self.lbl_stat_total_pages.setStyleSheet("font-size: 28px; font-weight: bold; color: #10B981;")
        l2.addWidget(self.lbl_stat_total_pages)
        stats_grid.addWidget(self.card_total_pages, 0, 1)

        self.card_finished_books = QFrame()
        self.card_finished_books.setStyleSheet(card_style)
        l3 = QVBoxLayout(self.card_finished_books)
        l3.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Повністю прочитано книг:</b>"))
        self.lbl_stat_finished_books = QLabel("0")
        self.lbl_stat_finished_books.setStyleSheet("font-size: 28px; font-weight: bold; color: #F59E0B;")
        l3.addWidget(self.lbl_stat_finished_books)
        stats_grid.addWidget(self.card_finished_books, 1, 0)

        self.card_days_read = QFrame()
        self.card_days_read.setStyleSheet(card_style)
        l4 = QVBoxLayout(self.card_days_read)
        l4.addWidget(QLabel("<b style='font-size: 14px; color: #94A3B8;'>Активні дні читання:</b>"))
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
        self.export_btn = QPushButton("💾 Експорт бази (.db)")
        self.export_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.export_btn.setStyleSheet(
            "background-color: #10B981; color: white; padding: 10px; font-weight: bold; border-radius: 5px; border: none;")

        self.import_btn = QPushButton("📂 Імпорт бази та викачування фото")
        self.import_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.import_btn.setStyleSheet(
            "background-color: #F59E0B; color: white; padding: 10px; font-weight: bold; border-radius: 5px; border: none;")

        backup_layout.addWidget(self.export_btn)
        backup_layout.addWidget(self.import_btn)
        layout.addLayout(backup_layout)

        layout.addStretch()
        tab.setLayout(layout)
        return tab