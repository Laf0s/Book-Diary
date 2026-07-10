import sys
import os
import sqlite3
import uuid
import requests
import shutil
from PyQt6.QtWidgets import (QApplication, QMessageBox, QInputDialog,
                             QFrame, QVBoxLayout, QLabel, QListWidgetItem, QFileDialog, QWidget)
from PyQt6.QtGui import QPixmap, QIcon, QDrag
from PyQt6.QtCore import Qt, pyqtSignal, QMimeData

from google_api import GoogleBooksService
from views.gui import BookDiaryWindow, SearchResultDialog, NotesDialog
from models.models import Book, DailyProgress
from database import DatabaseManager


class DraggableBookCard(QFrame):
    def __init__(self, book):
        super().__init__()
        self.book = book
        self.setFixedSize(100, 165)
        self.setStyleSheet("background: transparent; border: none;")
        self.drag_start_position = None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_start_position = event.pos()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton): return
        if not self.drag_start_position: return
        if (event.pos() - self.drag_start_position).manhattanLength() < 15: return

        drag = QDrag(self)
        mime = QMimeData()
        mime.setText(str(self.book.id))
        drag.setMimeData(mime)
        drag.setPixmap(self.grab())
        drag.setHotSpot(event.pos())
        drag.exec(Qt.DropAction.MoveAction)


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


class AuthManager:
    def __init__(self):
        self.conn = sqlite3.connect("master.db")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT, db_filename TEXT)")
        self.conn.commit()

    def register(self, username, password):
        if not username or not password: return None
        try:
            db_file = f"lib_{uuid.uuid4().hex[:8]}.db"
            self.conn.execute("INSERT INTO users VALUES (?, ?, ?)", (username, password, db_file))
            self.conn.commit()
            return db_file
        except sqlite3.IntegrityError:
            return None

    def login(self, username, password):
        cur = self.conn.cursor()
        cur.execute("SELECT db_filename FROM users WHERE username=? AND password=?", (username, password))
        res = cur.fetchone()
        return res[0] if res else None


class AppController:
    def __init__(self):
        self.view = BookDiaryWindow()
        self.auth = AuthManager()
        self.api = GoogleBooksService()
        self.db = None
        self.current_reading_book = None
        self.current_detail_book = None
        self.show_stars = True
        self.setup_connections()
        self.view.controller = self

    def setup_connections(self):
        self.view.login_btn.clicked.connect(self.handle_login)
        self.view.register_btn.clicked.connect(self.handle_register)
        self.view.logout_btn.clicked.connect(self.handle_logout)
        self.view.detail_back_btn.clicked.connect(lambda: self.view.stack.setCurrentIndex(1))

        self.view.search_btn.clicked.connect(self.handle_search)
        self.view.update_progress_btn.clicked.connect(self.handle_update_progress)
        self.view.show_notes_btn.clicked.connect(self.show_current_book_notes)
        self.view.unread_list.itemDoubleClicked.connect(self.start_reading_from_plans)

        self.view.detail_start_btn.clicked.connect(self.start_reading_from_details)
        self.view.toggle_stars_btn.clicked.connect(self.toggle_stars_visibility)
        self.view.grid_widget.setAcceptDrops(True)

        self.view.detail_rating.currentIndexChanged.connect(self.auto_save_book_rating)

        self.view.local_search_input.textChanged.connect(lambda: self.refresh_ui())
        self.view.sort_combo.currentIndexChanged.connect(lambda: self.refresh_ui())
        self.view.add_to_shelf_btn.clicked.connect(self.put_selected_book_on_shelf)

        if hasattr(self.view, 'delete_btn'):
            self.view.delete_btn.clicked.connect(self.delete_book_from_list_tab)
        if hasattr(self.view, 'detail_remove_btn'): self.view.detail_remove_btn.clicked.connect(
            self.remove_selected_book_from_shelf)

        self.view.all_books_list.itemDoubleClicked.connect(
            lambda item: self.open_details_page(item.data(Qt.ItemDataRole.UserRole)))

        self.view.save_quick_notes_btn.clicked.connect(self.save_quick_notes_from_dashboard)

        if hasattr(self.view, 'refresh_stats_btn'):
            self.view.refresh_stats_btn.clicked.connect(self.calculate_statistics)

        if hasattr(self.view, 'export_btn'):
            self.view.export_btn.clicked.connect(self.export_pure_db)
        if hasattr(self.view, 'import_btn'):
            self.view.import_btn.clicked.connect(self.import_pure_db_and_download_covers)

    def drop_book_at_position(self, book_id, pos_x, pos_y):
        if not self.db: return
        col, row = (pos_x - 40) // 140, (pos_y - 65) // 200
        row, col = max(0, min(row, 3)), max(0, min(col, 6))

        all_books = self.db.get_all_books()
        current_dragged_book = next((b for b in all_books if str(b.id) == str(book_id)), None)
        if not current_dragged_book: return

        old_row, old_col = current_dragged_book.grid_row, current_dragged_book.grid_col
        occupied_book = self.is_cell_occupied(row, col, all_books)

        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            if occupied_book and str(occupied_book.id) != str(book_id):
                direct_conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?",
                                    (old_row, old_col, occupied_book.id))
            direct_conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?", (row, col, book_id))
            direct_conn.commit()
        except Exception as e:
            print(f"DEBUG Помилка переміщення: {e}")
        finally:
            if direct_conn: direct_conn.close()
        self.refresh_ui()

    def handle_login(self):
        user, pw = self.view.username_input.text().strip(), self.view.password_input.text().strip()
        db_file = self.auth.login(user, pw)
        if db_file:
            self.start_user_session(user, db_file)
        else:
            QMessageBox.warning(self.view, "Помилка", "Неправильний логін або пароль!")
            self.view.password_input.clear()

    def handle_register(self):
        user, pw = self.view.username_input.text().strip(), self.view.password_input.text().strip()
        if not user or not pw: return
        db_file = self.auth.register(user, pw)
        if db_file:
            self.start_user_session(user, db_file)
        else:
            QMessageBox.warning(self.view, "Помилка", "Користувач вже існує.")

    def start_user_session(self, username, db_file):
        self.db = DatabaseManager(db_file)
        self.view.user_lbl.setText(f"Користувач: {username}")
        self.view.username_input.clear()
        self.view.password_input.clear()
        self.refresh_ui()
        self.view.stack.setCurrentIndex(1)

    def handle_logout(self):
        self.db = None
        self.current_reading_book = None
        self.view.stack.setCurrentIndex(0)

    def fetch_pixmap_from_url(self, url):
        if not url: return None
        try:
            res = requests.get(url, timeout=3)
            pixmap = QPixmap()
            pixmap.loadFromData(res.content)
            return pixmap
        except:
            return None

    def download_cover(self, url: str, book_id: str) -> str:
        if not url: return ""
        os.makedirs("covers", exist_ok=True)
        filepath = f"covers/{book_id}.jpg"
        try:
            res = requests.get(url)
            with open(filepath, 'wb') as file:
                file.write(res.content)
            return filepath
        except:
            return ""

    def get_notes_text(self, book_id):
        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            cur = direct_conn.cursor()
            cur.execute(
                "SELECT reached_page, notes, date_logged FROM daily_progress WHERE book_id = ? ORDER BY id DESC",
                (book_id,))
            rows = cur.fetchall()

            # ВИПРАВЛЕНО: Чітко прописуємо українські фрази без знаків питання
            ignored_phrases = ["Розпочато читання", "Оновлено progress", "Оновлено прогрес", "Початок читання",
                               "Розпочато", ""]
            notes = [
                f"[{r[2] if r[2] else '---'}] стор. {r[0]}:\n{r[1]}"
                for r in rows
                if r[1] and r[1].strip() and r[1].strip() not in ignored_phrases
            ]
            return "\n\n".join(notes) if notes else "Нотатки відсутні."
        except Exception as e:
            print(f"DEBUG Помилка зчитування нотаток: {e}")
            return "Помилка завантаження нотаток."
        finally:
            if direct_conn: direct_conn.close()

    def is_cell_occupied(self, row, col, all_books):
        for b in all_books:
            if b.grid_row == row and b.grid_col == col: return b
        return None

    def find_first_empty_cell(self):
        if not self.db: return 0, 0
        all_books = self.db.get_all_books()
        ROWS, COLS = 4, 7
        for r in range(ROWS):
            for c in range(COLS):
                if not self.is_cell_occupied(r, c, all_books): return r, c
        return 0, 0

    def refresh_ui(self):
        if not self.db: return
        all_books = self.db.get_all_books()

        if hasattr(self.view, 'grid_widget') and self.view.grid_widget:
            for child in self.view.grid_widget.findChildren(QWidget):
                child.deleteLater()

        for book in all_books:
            if book.grid_row >= 0 and book.grid_col >= 0:
                card = self.create_book_card(book)
                card.setParent(self.view.grid_widget)

                pixel_x = 40 + (book.grid_col * 140)
                pixel_y = 40 + (book.grid_row * 200)

                card.move(pixel_x, pixel_y)
                card.show()

        self.update_all_books_list_ui(all_books)
        self.view.unread_list.clear()
        self.current_reading_book = None

        for book in all_books:
            if book.current_page == 0:
                item = QListWidgetItem(f"{book.title}\n{book.authors}")
                if book.local_cover_path and os.path.exists(book.local_cover_path):
                    item.setIcon(QIcon(book.local_cover_path))
                item.setData(Qt.ItemDataRole.UserRole, book)
                self.view.unread_list.addItem(item)
            elif 0 < book.current_page < book.page_count:
                self.current_reading_book = book

        if self.current_reading_book:
            b = self.current_reading_book
            self.view.title_lbl.setText(f"<b>{b.title}</b>")
            self.view.author_lbl.setText(f"Автор: {b.authors}")
            self.view.progress_lbl.setText(f"Прогрес: {b.current_page} / {b.page_count} ({b.page_progress_percent}%)")
            if b.local_cover_path and os.path.exists(b.local_cover_path):
                self.view.current_cover.setPixmap(QPixmap(b.local_cover_path))
            self.view.update_progress_btn.setEnabled(True)
            self.view.show_notes_btn.setEnabled(True)
            self.view.save_quick_notes_btn.setEnabled(True)
        else:
            self.view.title_lbl.setText("<b>Немає активної книги</b>")
            self.view.author_lbl.setText("")
            self.view.progress_lbl.setText("")
            self.view.current_cover.clear()
            self.view.update_progress_btn.setEnabled(False)
            self.view.show_notes_btn.setEnabled(False)
            self.view.save_quick_notes_btn.setEnabled(False)

        self.calculate_statistics()

    def create_book_card(self, book):
        card = DraggableBookCard(book)
        card.setFixedSize(100, 165)
        card.setStyleSheet("background: transparent; border: none;")
        card.setAcceptDrops(False)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)

        cover = ClickableLabel()
        cover.setFixedSize(100, 140)
        cover.setScaledContents(True)
        cover.setCursor(Qt.CursorShape.PointingHandCursor)
        cover.setAcceptDrops(False)

        if book.local_cover_path and os.path.exists(book.local_cover_path):
            cover.setPixmap(QPixmap(book.local_cover_path))
        else:
            cover.setText("?")
            cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cover.setStyleSheet("background-color: rgba(30, 41, 59, 0.5); border-radius: 4px; color: white;")

        cover.clicked.connect(lambda: self.open_details_page(book))
        layout.addWidget(cover)

        stars_container = QLabel()
        stars_container.setFixedHeight(20)
        stars_container.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stars_container.setAcceptDrops(False)

        if self.show_stars and hasattr(book, 'rating') and book.rating > 0:
            stars_container.setText("★" * book.rating)
            stars_container.setStyleSheet(
                "color: #F59E0B; font-size: 14px; font-weight: bold; background: transparent;")
        else:
            stars_container.setText("")

        layout.addWidget(stars_container)
        return card

    def toggle_stars_visibility(self):
        self.show_stars = not self.show_stars
        self.view.toggle_stars_btn.setText("Приховати зірки" if self.show_stars else "Показати зірки")
        self.refresh_ui()

    def handle_search(self):
        query = self.view.search_input.text().strip()
        if not query: return
        results = self.api.search_book(query)
        if not results: return

        dialog = SearchResultDialog(self.view)
        for r in results:
            item = QListWidgetItem(f"{r.get('title', 'Невідомо')}\n{r.get('authors', 'Невідомо')}")
            pixmap = self.fetch_pixmap_from_url(r.get('cover_url'))
            if pixmap: item.setIcon(QIcon(pixmap))
            dialog.list_widget.addItem(item)

        def on_select():
            row = dialog.list_widget.currentRow()
            if row >= 0:
                book_data = results[row]
                new_book = Book(
                    title=book_data['title'], authors=book_data['authors'],
                    page_count=book_data['page_count'], description=book_data['description'],
                    publisher=book_data['publisher'], language=book_data['language'],
                    isbn=book_data['isbn'], published_year=book_data['published_year'],
                    genres=book_data['genres'], cover_url=book_data['cover_url'],
                    google_id=book_data['google_id']
                )
                new_book.grid_row, new_book.grid_col = -1, -1
                new_book.local_cover_path = self.download_cover(new_book.cover_url, new_book.id)
                try:
                    self.db.add_book(new_book)
                except Exception as e:
                    print(f"DEBUG Помилка: {e}")
                self.refresh_ui()
                dialog.accept()

        dialog.select_btn.clicked.connect(on_select)
        dialog.exec()

    def handle_update_progress(self):
        b = self.current_reading_book
        if not b: return

        pages, ok = QInputDialog.getInt(
            self.view, "Оновлення прогресу",
            f"Введіть поточну сторінку (0 - {b.page_count}):",
            b.current_page, 0, b.page_count if b.page_count > 0 else 1000
        )

        if ok:
            notes = self.view.notes_input.toPlainText()
            progress = DailyProgress(book_id=b.id, reached_page=pages, notes=notes)
            self.db.add_progress(progress)
            self.view.notes_input.clear()

            b.current_page = pages

            self.refresh_ui()

    def show_current_book_notes(self):
        b = self.current_reading_book
        if b:
            dialog = NotesDialog(b.title, self.get_notes_text(b.id), self.view)
            dialog.exec()

    def start_reading_from_plans(self, item):
        book = item.data(Qt.ItemDataRole.UserRole)
        if book:
            progress = DailyProgress(book_id=book.id, reached_page=1, notes="Розпочато читання")
            self.db.add_progress(progress)

            book.current_page = 1

            self.refresh_ui()

    def open_details_page(self, book):
        self.current_detail_book = book
        self.view.detail_title.setText(book.title)
        self.view.detail_author.setText(f"Автор: {book.authors}")
        self.view.detail_publisher.setText(f"Видавництво: {book.publisher}")
        self.view.detail_year.setText(f"Рік: {book.published_year}")
        self.view.detail_isbn.setText(f"ISBN: {book.isbn}")
        self.view.detail_genres.setText(f"Жанри: {book.genres}")
        self.view.detail_pages.setText(f"Сторінок: {book.page_count}")
        self.view.detail_desc.setText(book.description if book.description else "Опис відсутній.")

        self.view.detail_notes.setText(self.get_notes_text(book.id))

        self.view.detail_rating.blockSignals(True)
        self.view.detail_rating.setCurrentIndex(getattr(book, 'rating', 0))
        self.view.detail_rating.blockSignals(False)

        if book.local_cover_path and os.path.exists(book.local_cover_path):
            self.view.detail_cover.setPixmap(QPixmap(book.local_cover_path))
        else:
            self.view.detail_cover.setText("Немає фото")

        if book.grid_row >= 0 and book.grid_col >= 0:
            if hasattr(self.view, 'detail_remove_btn'):
                self.view.detail_remove_btn.setVisible(True)
                self.view.detail_remove_btn.setText("Прибрати з полиці")
        else:
            if hasattr(self.view, 'detail_remove_btn'):
                self.view.detail_remove_btn.setVisible(False)

        self.view.stack.setCurrentIndex(2)

    def start_reading_from_details(self):
        b = self.current_detail_book
        if b:
            progress = DailyProgress(book_id=b.id, reached_page=1, notes="Розпочато читання")
            self.db.add_progress(progress)

            if hasattr(self.db, 'load_books'):
                self.db.load_books()
            elif hasattr(self.db, 'get_all_books'):
                self.db.books = self.db.get_all_books()

            self.current_detail_book = None

        self.view.stack.setCurrentIndex(1)
        self.view.tabs.setCurrentIndex(0)

        self.refresh_ui()

    def auto_save_book_rating(self, index):
        b = self.current_detail_book
        if not b: return
        b.rating = index

        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            direct_conn.execute("UPDATE books SET rating = ? WHERE id = ?", (index, b.id))
            direct_conn.commit()
            print(f"DEBUG: Рейтинг для книги '{b.title}' автоматично змінено на {index} зірок.")
        except Exception as e:
            print(f"DEBUG Помилка авто-рейтингу: {e}")
        finally:
            if direct_conn: direct_conn.close()

        self.refresh_ui()

    def save_book_rating(self):
        b = self.current_detail_book
        if not b: return

        updated_notes = self.view.detail_notes.toPlainText().strip()
        if not updated_notes: return

        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            direct_conn.execute(
                "INSERT INTO daily_progress (book_id, reached_page, notes, date_logged) VALUES (?, ?, ?, CURRENT_DATE)",
                (b.id, getattr(b, 'current_page', 0), updated_notes)
            )
            direct_conn.commit()
            QMessageBox.information(self.view, "Збережено", "Нові нотатки успішно додано до історії книги!")
        except Exception as e:
            print(f"DEBUG Помилка нотаток: {e}")
        finally:
            if direct_conn: direct_conn.close()
        self.refresh_ui()

    def save_quick_notes_from_dashboard(self):
        b = self.current_reading_book
        if not b: return
        text = self.view.notes_input.toPlainText().strip()
        if not text: return

        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            direct_conn.execute(
                "INSERT INTO daily_progress (book_id, reached_page, notes, date_logged) VALUES (?, ?, ?, CURRENT_DATE)",
                (b.id, b.current_page, text)
            )
            direct_conn.commit()
            QMessageBox.information(self.view, "Успіх", "Швидку нотатку додано!")
            self.view.notes_input.clear()
            self.refresh_ui()
        except Exception as e:
            print(f"DEBUG Помилка нотатки: {e}")
        finally:
            if direct_conn: direct_conn.close()

    def update_all_books_list_ui(self, all_books):
        self.view.all_books_list.clear()
        search_text = self.view.local_search_input.text().lower().strip()
        sort_type = self.view.sort_combo.currentText()

        filtered_books = [b for b in all_books if search_text in b.title.lower() or search_text in b.authors.lower()]

        if sort_type == "Назва (А-Я)":
            filtered_books.sort(key=lambda x: x.title)
        elif sort_type == "Рейтинг (Високий)":
            filtered_books.sort(key=lambda x: getattr(x, 'rating', 0), reverse=True)
        elif sort_type == "Рейтинг (Низький)":
            filtered_books.sort(key=lambda x: getattr(x, 'rating', 0))

        for book in filtered_books:
            status = "📖 На полиці" if book.grid_row >= 0 and book.grid_col >= 0 else "📦 В архіві"
            stars = "★" * getattr(book, 'rating', 0) if getattr(book, 'rating', 0) > 0 else "немає"
            item = QListWidgetItem(f"{book.title} — {book.authors}\n[{status}] | Оцінка: {stars}")
            if book.local_cover_path and os.path.exists(book.local_cover_path): item.setIcon(
                QIcon(book.local_cover_path))
            item.setData(Qt.ItemDataRole.UserRole, book)
            self.view.all_books_list.addItem(item)

    def put_selected_book_on_shelf(self):
        current_item = self.view.all_books_list.currentItem()
        if not current_item: return
        book = current_item.data(Qt.ItemDataRole.UserRole)
        if book.grid_row >= 0 and book.grid_col >= 0: return

        free_row, free_col = self.find_first_empty_cell()
        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            direct_conn.execute("UPDATE books SET grid_row = ?, grid_col = ? WHERE id = ?",
                                (free_row, free_col, book.id))
            direct_conn.commit()
        except Exception as e:
            print(f"DEBUG Помилка: {e}")
        finally:
            if direct_conn: direct_conn.close()
        self.refresh_ui()

    def remove_selected_book_from_shelf(self):
        b = self.current_detail_book
        if not b: return
        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            direct_conn.execute("UPDATE books SET grid_row = -1, grid_col = -1 WHERE id = ?", (b.id,))
            direct_conn.commit()
            self.view.stack.setCurrentIndex(1)
        except Exception as e:
            print(f"DEBUG Помилка: {e}")
        finally:
            if direct_conn: direct_conn.close()
        self.refresh_ui()

    def delete_book_from_list_tab(self):
        current_item = self.view.all_books_list.currentItem()
        if not current_item:
            QMessageBox.warning(self.view, "Увага", "Виберіть книгу зі списку для видалення!")
            return

        book = current_item.data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(
            self.view, "Повне видалення",
            f"Ви впевнені, що хочете НАЗОВСІМ видалити книгу '{book.title}' та всю її історію читання з бази даних?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            direct_conn = None
            try:
                db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
                direct_conn = sqlite3.connect(db_file)
                direct_conn.execute("DELETE FROM books WHERE id = ?", (book.id,))
                direct_conn.execute("DELETE FROM daily_progress WHERE book_id = ?", (book.id,))
                direct_conn.commit()
                print(f"DEBUG: Книгу '{book.title}' видалено назовсім.")
            except Exception as e:
                print(f"DEBUG Помилка видалення: {e}")
            finally:
                if direct_conn: direct_conn.close()
            self.refresh_ui()

    def calculate_statistics(self):
        if not self.db: return

        direct_conn = None
        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            direct_conn = sqlite3.connect(db_file)
            cursor = direct_conn.cursor()

            cursor.execute("SELECT COUNT(*) FROM books")
            total_books = cursor.fetchone()[0]
            self.view.lbl_stat_total_books.setText(str(total_books))

            cursor.execute("SELECT SUM(current_page) FROM books")
            total_pages = cursor.fetchone()[0]
            self.view.lbl_stat_total_pages.setText(str(total_pages if total_pages else 0))

            cursor.execute("SELECT COUNT(*) FROM books WHERE current_page >= page_count AND page_count > 0")
            finished_books = cursor.fetchone()[0]
            self.view.lbl_stat_finished_books.setText(str(finished_books))

            cursor.execute("SELECT COUNT(DISTINCT date_logged) FROM daily_progress")
            days_read = cursor.fetchone()[0]
            self.view.lbl_stat_days_read.setText(str(days_read))

        except Exception as e:
            print(f"DEBUG Помилка розрахунку статистики: {e}")
        finally:
            if direct_conn: direct_conn.close()

    def export_pure_db(self):
        if not self.db: return

        db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"

        save_path, _ = QFileDialog.getSaveFileName(
            self.view, "Експорт бази даних", "my_library.db", "SQLite Database (*.db)"
        )
        if not save_path: return

        try:
            shutil.copy2(db_file, save_path)
            QMessageBox.information(self.view, "Успіх", "Файл бази даних успішно експортовано!")
        except Exception as e:
            QMessageBox.critical(self.view, "Помилка", f"Не вдалося експортувати базу: {e}")

    def import_pure_db_and_download_covers(self):
        if not self.db: return

        file_path, _ = QFileDialog.getOpenFileName(
            self.view, "Імпорт бази даних", "", "SQLite Database (*.db)"
        )
        if not file_path: return

        reply = QMessageBox.question(
            self.view, "Підтвердження імпорту",
            "Ця дія замінить твою поточну бібліотеку та завантажить усі обкладинки заново з інтернету. Продовжити?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes: return

        try:
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"

            if hasattr(self.db, 'conn') and self.db.conn:
                self.db.conn.close()

            shutil.copy2(file_path, db_file)

            self.db = DatabaseManager(db_file)

            if not os.path.exists("covers"):
                os.makedirs("covers")

            direct_conn = sqlite3.connect(db_file)
            cursor = direct_conn.cursor()
            cursor.execute("SELECT id, cover_url FROM books")
            rows = cursor.fetchall()

            downloaded_count = 0
            for book_id, cover_url in rows:
                if cover_url and cover_url.strip():
                    new_local_path = self.download_cover(cover_url, book_id)

                    if new_local_path and os.path.exists(new_local_path):
                        cursor.execute(
                            "UPDATE books SET local_cover_path = ? WHERE id = ?",
                            (new_local_path, book_id)
                        )
                        downloaded_count += 1

            direct_conn.commit()
            direct_conn.close()

            QMessageBox.information(
                self.view, "Успіх",
                f"Базу успішно імпортовано! Наново завантажено обкладинок: {downloaded_count}"
            )

            self.refresh_ui()

        except Exception as e:
            QMessageBox.critical(self.view, "Помилка", f"Не вдалося виконати імпорт: {e}")
            db_file = self.db.db_filename if hasattr(self.db, 'db_filename') else "book_diary.db"
            self.db = DatabaseManager(db_file)

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    controller = AppController()
    controller.view.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()