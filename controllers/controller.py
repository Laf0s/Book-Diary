import logging
from datetime import datetime
from models.models import DailyProgress, Book, Shelf
from database import DatabaseInitializer, BookRepository, AuthManager, DatabaseCore, ProgressRepository, ShelfRepository
from utils.utils import FileService
from utils.session import SessionManager
from google_api import GoogleBooksService
from ksd_api import KsdBooksService
from views.gui import BookDiaryWindow

logger = logging.getLogger(__name__)


class AppController:
    def __init__(self, google_api_key: str = ""):
        self.view = BookDiaryWindow()
        self.view.controller = self
        self.auth = AuthManager()
        self.current_reading_book = None
        self.current_detail_book = None
        self.show_stars = False
        self.core = None
        self.book_repo = None
        self.progress_repo = None
        self.shelf_repo = None
        self.current_shelf_id = None

        self.setup_view_connections()
        self.google_service = GoogleBooksService(google_api_key)
        self.ksd_service = KsdBooksService()
        self.active_api = self.ksd_service

        last_user = SessionManager.get_last_user()
        if last_user:
            self.view.set_login_defaults(last_user)


    def setup_view_connections(self):
        self.view.connect_signals(
            login=self.handle_login,
            register=self.handle_register,
            logout=self.handle_logout,
            search=self.handle_search,
            update_progress=self.handle_update_progress,
            show_notes=self.show_current_book_notes,
            start_reading=self.start_reading_from_plans,
            start_details=self.start_reading_from_details,
            toggle_stars=self.toggle_stars_visibility,
            save_rating=self.auto_save_book_rating,
            search_text_changed=self.refresh_ui,
            sort_changed=self.refresh_ui,
            add_to_shelf=self.put_selected_book_on_shelf,
            shelf_settings = self.handle_open_shelf_settings,
            delete_book=self.delete_book_from_list_tab,
            remove_from_shelf=self.remove_selected_book_from_shelf,
            open_details=self.open_details_page,
            save_notes=self.save_quick_notes_from_dashboard,
            refresh_stats=self.calculate_statistics,
            export_db=self.export_pure_db,
            import_db=self.import_pure_db_and_download_covers,
            add_searched_book=self.handle_add_searched_book,
            create_shelf=self.handle_create_shelf_from_overlay,
            delete_shelf=self.handle_delete_shelf_from_overlay,
            select_shelf = self.handle_select_shelf_view
        )

    def handle_register(self):
        user, pw = self.view.get_login_credentials()
        if not user or not pw:
            self.view.show_toast("Введіть логін та пароль!", "error")
            return

        db_file = self.auth.register(user, pw)
        if db_file:
            self.start_user_session(user, db_file)
        else:
            self.view.show_toast("Помилка реєстрації: користувач існує.", "error")

    def start_user_session(self, username, db_file):
        self.core = DatabaseCore(db_file)
        DatabaseInitializer.init_user_db(self.core)
        self.book_repo = BookRepository(self.core)
        self.progress_repo = ProgressRepository(self.core)
        self.shelf_repo = ShelfRepository(self.core)
        self.current_shelf_id = SessionManager.get_current_shelf_id()
        SessionManager.save_session(username, self.current_shelf_id)
        self.view.set_user_label(username)
        if self.current_shelf_id and self.shelf_repo.get_shelf_by_id(self.current_shelf_id):
            self.switch_shelf(self.current_shelf_id)
        else:
            all_shelves = self.shelf_repo.get_all_shelves()
            if all_shelves:
                self.switch_shelf(all_shelves[0].id)
        self.refresh_ui()
        self.view.go_to_main_screen()

    def handle_login(self):
        username, password = self.view.get_login_credentials()
        if not username or not password:
            self.view.show_toast("Введіть логін та пароль!", "error")
            return
        db_file = self.auth.login(username, password)
        if db_file:
            self.start_user_session(username, db_file)
        else:
            self.view.show_toast("Невірний логін або пароль", "error")

    def handle_logout(self):
        if self.current_shelf_id:
            SessionManager.save_current_shelf(self.current_shelf_id)
        self.core = None
        self.book_repo = None
        self.progress_repo = None
        self.shelf_repo = None
        self.current_reading_book = None
        self.current_detail_book = None
        self.current_shelf_id = None
        self.view.reset_login_screen()

        last_user = SessionManager.get_last_user()
        if last_user:
            self.view.set_login_defaults(last_user)

    def refresh_ui(self):
        if not self.book_repo: return
        all_books = self.book_repo.get_all_books()

        self.update_all_books_list_ui(all_books)

        shelves = self.shelf_repo.get_all_shelves()
        current_shelf = next((s for s in shelves if s.id == self.current_shelf_id), None)
        if current_shelf:
            shelf_books = self.book_repo.get_books_by_shelf(self.current_shelf_id)

            self.view.render_bookshelf(
                shelf=current_shelf,
                books=shelf_books,
                show_stars=self.show_stars,
                on_click_callback=self.open_details_page
            )
        else:
            self.view.render_bookshelf(None, [], self.show_stars, self.open_details_page)

        active_books = [b for b in all_books if b.current_page < b.page_count and b.in_queue == 1]
        active_books.sort(key=lambda b: b.last_interaction or "", reverse=True)
        reading_books = [b for b in active_books if b.current_page > 0]
        self.current_reading_book = reading_books[0] if reading_books else None

        queue_books = [b for b in active_books if b != self.current_reading_book]
        self.view.render_unread_list(queue_books)
        self.view.update_dashboard(self.current_reading_book)
        self.calculate_statistics()

    def update_all_books_list_ui(self, all_books):
        search_text, sort_type = self.view.get_list_filters()

        filtered = [b for b in all_books if search_text in b.title.lower() or search_text in b.authors.lower()]

        sort_map = {
            "Назва (А-Я)": (lambda x: x.title.lower(), False),
            "Назва (Я-А)": (lambda x: x.title.lower(), True),
            "Рейтинг (Найкращі)": (lambda x: getattr(x, 'rating', 0), True),
            "Рейтинг (Найгірші)": (lambda x: getattr(x, 'rating', 0), False),
            "Сторінки (Найменші)": (lambda x: getattr(x, 'page_count', 0), False),
            "Сторінки (Найбільші)": (lambda x: getattr(x, 'page_count', 0), True),
            "Прогрес (Найменший)": (lambda x: getattr(x, 'page_progress_percent', 0), False),
            "Прогрес (Найбільший)": (lambda x: getattr(x, 'page_progress_percent', 0), True),
        }

        if sort_type in sort_map:
            key_func, reverse_flag = sort_map[sort_type]
            filtered.sort(key=key_func, reverse=reverse_flag)

        self.view.render_books_list(filtered)

    def handle_search(self):
        query = self.view.get_search_query()
        if not query: return

        results = self.active_api.search_book(query)
        if not results:
            self.view.show_toast("Нічого не знайдено.", "info")
            return

        self.view.show_search_results_view(results)

    def handle_add_searched_book(self):
        selected_book = self.view.get_selected_search_result()

        if not selected_book:
            self.view.show_toast("Будь ласка, оберіть книгу зі списку!", "info")
            return

        selected_book.local_cover_path = FileService.download_cover(selected_book.cover_url, str(selected_book.id))
        selected_book.shelf_id = None
        selected_book.grid_row = -1
        selected_book.grid_col = -1

        self.book_repo.add_book(selected_book)
        self.view.show_toast(f"Книгу '{selected_book.title}' успішно додано!", "success")
        self.view.go_to_main_screen()
        self.refresh_ui()

    def get_notes_text(self, book_id):
        if not self.progress_repo:
            return ""

        try:
            rows = self.progress_repo.get_book_notes(book_id)
            notes = []
            for r in rows:
                if r['entry_type'] in ['note', 'quote']:
                    page = r.get('reached_page', '---')
                    text = r.get('notes', '')
                    prefix = "Цитата" if r['entry_type'] == 'quote' else "Нотатка"
                    notes.append(f"[{prefix} | Стор. {page}]:\n{text}")

            return "\n\n".join(notes) if notes else "Нотаток для цієї книги ще немає."
        except Exception as e:
            logger.error(f"Помилка завантаження нотаток: {e}")
            return "Не вдалося завантажити нотатки."

    def toggle_stars_visibility(self):
        self.show_stars = not self.show_stars
        self.view.set_toggle_stars_button_text(self.show_stars)
        self.refresh_ui()

    def handle_update_progress(self):
        b = self.current_reading_book
        if not b: return

        pages, notes, ok = self.view.show_progress_dialog(b.current_page, b.page_count)

        if ok and pages > 0:
            entry_type = "note" if notes else "progress"
            progress = DailyProgress(
                book_id=b.id,
                reached_page=pages,
                entry_type=entry_type,
                notes=notes if notes else "Читання"
            )

            self.progress_repo.add_progress(progress, b.page_count)

            self.view.clear_quick_notes()
            b.current_page = pages

            if (pages >= b.page_count) and (b.page_count > 0):
                self.view.show_toast("Вітаємо! Ви завершили книгу!", "success")
            else:
                self.view.show_toast("Прогрес успішно оновлено!", "success")

            self.refresh_ui()

    def show_current_book_notes(self):
        b = self.current_reading_book
        if b:
            self.view.show_notes_dialog(b.title, self.get_notes_text(b.id))

    def _start_reading_book(self, book):
        progress = DailyProgress(
            book_id=book.id,
            reached_page=1,
            entry_type="progress",
            notes="Початок читання"
        )
        self.progress_repo.add_progress(progress, book.page_count)
        book.current_page = 1
        self.view.show_toast(f"Розпочато читання: {book.title}", "success")
        self.refresh_ui()

    def start_reading_from_plans(self, item):
        book = self.view.get_book_from_item(item)
        if book:
            self._start_reading_book(book)

    def start_reading_from_details(self):
        if self.current_detail_book:
            self._start_reading_book(self.current_detail_book)
            self.current_detail_book = None
            self.view.go_to_main_screen()

    def open_details_page(self, book):
        self.current_detail_book = book
        notes_text = self.get_notes_text(book.id)
        self.view.update_details_page(book, notes_text)
        self.view.go_to_details_tab()

    def auto_save_book_rating(self, index):
        b = self.current_detail_book
        if not b or not self.book_repo: return
        b.rating = index
        self.book_repo.update_rating(b.id, index)
        self.refresh_ui()

    def save_quick_notes_from_dashboard(self):
        b = self.current_reading_book
        if not b or not self.progress_repo: return

        text = self.view.get_quick_notes_text()
        if not text: return

        progress = DailyProgress(
            book_id=b.id,
            reached_page=b.current_page,
            entry_type="note",
            notes=text
        )

        self.progress_repo.add_progress(progress, b.page_count)
        self.view.show_toast("Нотатку успішно збережено!", "success")
        self.view.clear_quick_notes()
        self.refresh_ui()

    def archive_book_from_queue(self, book):
        if not self.book_repo: return
        self.book_repo.toggle_queue_status(book.id, 0)
        self.view.show_toast(f"Книгу '{book.title}' архівовано", "info")
        self.refresh_ui()

    def drop_book_at_position(self, book_id, pos_x, pos_y):
        if not self.book_repo: return

        shelves = self.shelf_repo.get_all_shelves()
        current_shelf = next((s for s in shelves if s.id == self.current_shelf_id), None)
        if not current_shelf: return
        if not isinstance(current_shelf, Shelf):
            return

        cell_width = current_shelf.card_width + current_shelf.col_spacing
        cell_height = current_shelf.card_height + current_shelf.row_spacing

        col = max(0, (pos_x - current_shelf.padding_left) // cell_width)
        row = max(0, (pos_y - current_shelf.padding_top) // cell_height)

        row = max(0, min(row, current_shelf.row_count - 1))
        col = max(0, min(col, current_shelf.columns_count - 1))

        shelf_books = self.book_repo.get_books_by_shelf(self.current_shelf_id)
        current_dragged_book = next((b for b in shelf_books if str(b.id) == str(book_id)), None)

        if not isinstance(current_dragged_book, Book):
            return

        old_row, old_col = current_dragged_book.grid_row, current_dragged_book.grid_col
        occupied_book = self.is_cell_occupied(row, col, shelf_books)

        swap_id = None
        if isinstance(occupied_book, Book) and str(occupied_book.id) != str(book_id):
            swap_id = occupied_book.id

        self.book_repo.update_book_position(
            book_id=book_id,
            shelf_id=self.current_shelf_id,
            row=row,
            col=col,
            old_row=old_row,
            old_col=old_col,
            swap_book_id=swap_id
        )
        self.refresh_ui()

    def put_selected_book_on_shelf(self):
        book = self.view.get_selected_book_from_list()
        if not book:
            self.view.show_toast("Виберіть книгу для розміщення!", "info")
            return

        all_shelves = self.shelf_repo.get_all_shelves()
        if not all_shelves:
            self.view.show_toast("Спочатку створіть хоча б одну полицю!", "warning")
            return

        target_shelf_id = self.view.ask_select_shelf(all_shelves, f"Куди поставити '{book.title}'?")
        if target_shelf_id:
            target_shelf = self.shelf_repo.get_shelf_by_id(target_shelf_id)
            free_row, free_col = self.find_first_empty_cell()

            if free_row == -1:
                self.view.show_toast(f"На полиці '{target_shelf.name}' немає вільних місць!", "error")
                return

            self.book_repo.update_book_position(
                book_id=book.id,
                shelf_id=target_shelf_id,
                row=free_row,
                col=free_col
            )
            self.view.show_toast(f"Книгу успішно додано на полицю '{target_shelf.name}'!", "success")
            self.refresh_ui()

    def find_first_empty_cell(self):
        if not self.book_repo: return 0, 0
        shelves = self.shelf_repo.get_all_shelves()
        current_shelf = next((s for s in shelves if s.id == self.current_shelf_id), None)
        if not current_shelf: return 0, 0

        shelf_books = self.book_repo.get_books_by_shelf(self.current_shelf_id)
        if not isinstance(current_shelf, Shelf): return -1, -1

        for r in range(current_shelf.row_count):
            for c in range(current_shelf.columns_count):
                if not self.is_cell_occupied(r, c, shelf_books): return r, c
        return -1, -1

    @staticmethod
    def is_cell_occupied(row, col, all_books):
        for b in all_books:
            if b.grid_row == row and b.grid_col == col: return b
        return None

    def remove_selected_book_from_shelf(self):
        b = self.current_detail_book
        if not b or not self.book_repo: return
        self.book_repo.remove_from_shelf(b.id)
        self.view.go_back()
        self.refresh_ui()

    def delete_book_from_list_tab(self):
        book = self.view.get_selected_book_from_list()
        if not book:
            self.view.show_toast("Виберіть книгу для видалення!", "info")
            return

        if self.view.confirm_action("Видалення книги", f"Ви впевнені, що хочете видалити '{book.title}'?"):
            if self.book_repo:
                self.book_repo.delete_book(book.id)
                self.refresh_ui()
                self.view.show_toast("Книгу успішно видалено!", "success")

    def export_pure_db(self):
        if not self.core: return
        current_time = datetime.now().strftime("%Y_%m_%d_%H_%M")
        default_filename = f"library_backup_{current_time}.db"
        save_path = self.view.ask_save_file_path("Зберегти базу даних", default_filename)
        if not save_path: return

        success = FileService.backup_database(self.core.db_path, save_path)
        if success:
            self.view.show_toast("Базу успішно експортовано!", "success")
        else:
            self.view.show_toast("Помилка при експорті бази даних!", "error")

    def import_pure_db_and_download_covers(self):
        if not self.core: return
        file_path = self.view.ask_open_file_path("Відкрити базу даних")
        if not file_path: return

        if self.view.confirm_action("Відновлення бази", "Поточна база буде перезаписана. Продовжити?"):
            success = FileService.restore_database(file_path, self.core.db_path)

            if success:
                try:

                    self.shelf_repo = ShelfRepository(self.core)
                    shelves = self.shelf_repo.get_all_shelves()

                    if shelves:
                        shelf_ids = [s.id for s in shelves]
                        if self.current_shelf_id not in shelf_ids:
                            self.current_shelf_id = shelves[0].id
                            SessionManager.save_current_shelf(self.current_shelf_id)
                    else:
                        self.current_shelf_id = ""
                        SessionManager.save_current_shelf("")

                    all_books = self.book_repo.get_all_books()
                    downloaded_count = 0

                    for book in all_books:
                        if not FileService.file_exists(book.local_cover_path):
                            if book.cover_url and book.cover_url.strip():
                                new_local_path = FileService.download_cover(book.cover_url, str(book.id))

                                if FileService.file_exists(new_local_path):
                                    self.book_repo.update_local_cover_path(book.id, new_local_path)
                                    downloaded_count += 1

                    self.refresh_ui()
                    self.view.show_toast(f"Імпорт успішний! Завантажено обкладинок: {downloaded_count}", "success")

                except Exception as e:
                    logger.error(f"Помилка завантаження обкладинок: {e}")
                    self.view.show_toast("Базу відновлено, але помилка з обкладинками", "error")
            else:
                self.view.show_toast("Помилка імпорту бази даних!", "error")

    def calculate_statistics(self):
        if not self.progress_repo: return
        try:
            stats = self.progress_repo.get_statistics_data()
            self.view.update_statistics_display(*stats)
        except Exception as e:
            logger.error(f"Помилка статистики: {e}")

    def switch_shelf(self, shelf_id: str):
        self.current_shelf_id = shelf_id
        SessionManager.save_current_shelf(shelf_id)
        selected_shelf = self.shelf_repo.get_shelf_by_id(shelf_id)
        if selected_shelf:
            self.view.set_current_shelf_title(selected_shelf.name)

        self.refresh_ui()

    def handle_create_shelf_from_overlay(self):
        new_shelf = Shelf(
            name="Нова полиця",
            row_count=4,
            columns_count=7,
            bg_image_path="",
            padding_top=50,
            padding_left=40,
            row_spacing=45,
            col_spacing=25
        )

        if self.shelf_repo.add_shelf(new_shelf):
            self.view.show_toast("Нову полицю створено!", "success")
            return new_shelf
        else:
            self.view.show_toast("Помилка збереження полиці!", "error")
            return None

    def handle_delete_shelf_from_overlay(self, shelf_id: str):
        success = self.shelf_repo.delete_shelf(shelf_id)
        if success:
            self.view.show_toast("Полицю успішно видалено", "info")

            if getattr(self, 'current_shelf_id', None) == shelf_id:
                shelves = self.shelf_repo.get_all_shelves()
                new_active_id = shelves[0].id if shelves else ""
                self.switch_shelf(new_active_id)
            else:
                self.refresh_ui()

        return success



    def handle_select_shelf_view(self):
        all_shelves = self.shelf_repo.get_all_shelves()

        shelf_id = self.view.ask_select_shelf(
            all_shelves,
            "Керування полицями",
            create_cb=self.handle_create_shelf_from_overlay,
            delete_cb=self.handle_delete_shelf_from_overlay
        )

        if shelf_id:
            self.switch_shelf(shelf_id)

    def handle_open_shelf_settings(self):
        shelf = self.shelf_repo.get_shelf_by_id(self.current_shelf_id)
        if not shelf:
            return

        def on_live_changed(updated_shelf):
            if updated_shelf.row_count != shelf.row_count or updated_shelf.columns_count != shelf.columns_count:
                self.handle_shelf_resize_and_relocate(shelf.id, updated_shelf.row_count, updated_shelf.columns_count)
            self.shelf_repo.update_shelf(updated_shelf)
            self.refresh_ui()

        self.view.shelf_settings_overlay.open_settings(shelf, on_live_changed)

    def handle_shelf_resize_and_relocate(self, shelf_id: str, new_rows: int, new_cols: int):
        shelf_books = self.book_repo.get_books_by_shelf(shelf_id)

        out_of_bounds_books = []
        valid_books = []

        for book in shelf_books:
            if book.grid_row is not None and book.grid_col is not None:
                if book.grid_row < new_rows and book.grid_col < new_cols:
                    valid_books.append(book)
                else:
                    out_of_bounds_books.append(book)
            else:
                out_of_bounds_books.append(book)

        for book in out_of_bounds_books:
            found_slot = False

            for r in range(new_rows):
                for c in range(new_cols):
                    if not self.is_cell_occupied(r, c, valid_books):
                        self.book_repo.update_book_position(
                            book_id=book.id,
                            shelf_id=shelf_id,
                            row=r,
                            col=c
                        )
                        book.grid_row = r
                        book.grid_col = c
                        valid_books.append(book)
                        found_slot = True
                        break
                if found_slot:
                    break

            if not found_slot:
                self.book_repo.update_book_position(
                    book_id=book.id,
                    shelf_id="",
                    row=-1,
                    col=-1
                )
