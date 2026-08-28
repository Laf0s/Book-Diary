import logging
import uuid
from api_client import ApiClient
from models.models import DailyProgress, Book, Shelf
from utils.utils import FileService

logger = logging.getLogger(__name__)


class AppController:
    def __init__(self, view_instance):
        self.view = view_instance
        self.view.controller = self

        self.current_user_id = None
        self.current_username = ""
        self.current_shelf_id = None
        self.current_reading_book = None
        self.current_detail_book = None
        self.show_stars = False
        self.setup_view_connections()

        session = FileService.load_session()
        if session and session.get("user_id"):
            self.current_user_id = session["user_id"]
            self.current_username = session.get("username", "")
            self.current_shelf_id = session.get("current_shelf_id")

            self.view.set_login_defaults(self.current_username)
            self.init_after_login()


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
            add_searched_book=self.handle_add_searched_book,
            create_shelf=self.handle_create_shelf_from_overlay,
            delete_shelf=self.handle_delete_shelf_from_overlay,
            select_shelf = self.handle_select_shelf_view
        )

    def handle_register(self):
        username, password = self.view.get_login_credentials()
        if not username or not password:
            self.view.show_toast("Введіть логін та пароль!", "error")
            return

        user_data = ApiClient.register(username, password)
        if user_data:
            self.start_user_session(user_data["id"], username)
        else:
            self.view.show_toast("Помилка реєстрації: користувач існує.", "error")

    def start_user_session(self, user_id, username):
        self.current_user_id = user_id
        self.current_username = username
        self.init_after_login()

    def init_after_login(self):
        self.view.set_user_label(self.current_username)

        shelves = ApiClient.get_all_shelves(self.current_user_id)
        if shelves:
            if not self.current_shelf_id or not any(s["id"] == self.current_shelf_id for s in shelves):
                self.current_shelf_id = shelves[0]["id"]
            self.switch_shelf(self.current_shelf_id)

        self.refresh_ui()
        self.view.go_to_main_screen()

    def handle_login(self):
        username, password = self.view.get_login_credentials()
        if not username or not password:
            self.view.show_toast("Введіть логін та пароль!", "error")
            return
        user_data = ApiClient.login(username, password)
        if user_data:
            self.start_user_session(user_data["id"], username)
        else:
            self.view.show_toast("Невірний логін або пароль", "error")

    def handle_logout(self):
        self.current_user_id = None
        self.current_username = ""
        self.current_shelf_id = None
        FileService.save_session({})
        self.view.reset_login_screen()

    def refresh_ui(self):
        if not self.current_user_id:
            return
        books_raw = ApiClient.get_all_books(self.current_user_id)
        all_books = [Book(**b) for b in books_raw]

        self.update_all_books_list_ui(all_books)

        shelves_raw = ApiClient.get_all_shelves(self.current_user_id)
        shelves = [Shelf(**s) for s in shelves_raw]

        current_shelf = next((s for s in shelves if s.id == self.current_shelf_id), None)
        if current_shelf:
            shelf_books = [b for b in all_books if b.shelf_id == self.current_shelf_id]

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
        #self.calculate_statistics()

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

        results_raw = ApiClient.search_global(query, force_external=False)
        if not results_raw:
            self.view.show_toast("Нічого не знайдено.", "info")
            return

        results = [Book(**r) for r in results_raw]

        self.view.show_search_results_view(results)

    def handle_add_searched_book(self):
        selected_book = self.view.get_selected_search_result()
        if not selected_book:
            self.view.show_toast("Будь ласка, оберіть книгу зі списку!", "info")
            return

        # Тепер selected_book - це об'єкт Book, звертаємося через крапку
        # Використовуємо getattr для полів, яких може не бути в базовій моделі
        cover_url = getattr(selected_book, "cover_url", "")
        google_id = getattr(selected_book, "google_id", "book")

        local_cover = FileService.download_cover(cover_url, google_id)

        book_payload = {
            "id": str(uuid.uuid4()),
            "title": getattr(selected_book, "title", "Без назви"),
            "authors": getattr(selected_book, "authors", ""),
            "google_id": google_id,
            "isbn": getattr(selected_book, "isbn", ""),
            "translators": getattr(selected_book, "translators", ""),
            "publisher": getattr(selected_book, "publisher", ""),
            "published_year": getattr(selected_book, "published_year", ""),
            "description": getattr(selected_book, "description", ""),
            "genres": getattr(selected_book, "genres", getattr(selected_book, "genre", "")),
            "page_count": getattr(selected_book, "page_count", 0),
            "language": getattr(selected_book, "language", ""),
            "cover_url": cover_url,
            "local_cover_path": local_cover,
            "info_link": getattr(selected_book, "info_link", ""),
            "series": getattr(selected_book, "series", ""),
            "author_info": getattr(selected_book, "author_info", ""),
        }

        new_book = ApiClient.add_book(self.current_user_id, book_payload)
        if new_book:
            self.view.show_toast("Книгу успішно додано!", "success")
            self.view.go_to_main_screen()
            self.refresh_ui()
        else:
            self.view.show_toast("Помилка додавання книги", "error")
#################
    def get_notes_text(self, book_id):
        try:
            notes_raw = ApiClient.get_book_progress(self.current_user_id, book_id)
            return self._format_notes(notes_raw)
        except Exception as e:
            logger.error(f"Помилка завантаження нотаток: {e}")
            return "Не вдалося завантажити нотатки."
#######################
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
            prog_data = {
                "book_id": b.id,
                "reached_page": pages,
                "timestamp": "2026-01-01T00:00:00",
                "entry_type": entry_type,
                "notes": notes if notes else "Читання"
            }

            if ApiClient.add_progress(self.current_user_id, prog_data):
                ApiClient.update_book(self.current_user_id, b.id, {"current_page": pages})
                self.view.clear_quick_notes()

                if pages >= b.page_count and b.page_count > 0:
                    self.view.show_toast("Вітаємо! Ви завершили книгу!", "success")
                else:
                    self.view.show_toast("Прогрес оновлено!", "success")
                self.refresh_ui()

    def show_current_book_notes(self):
        b = self.current_reading_book
        if b:
            notes_raw = ApiClient.get_book_progress(self.current_user_id, b.id)
            self.view.show_notes_dialog(b.title, self._format_notes(notes_raw))

    def _start_reading_book(self, book):
        progress_data = {
            "book_id": book.id,
            "reached_page": 1,
            "timestamp": "2026-01-01T00:00:00",
            "entry_type": "progress",
            "notes": "Початок читання"
        }
        if ApiClient.add_progress(self.current_user_id, progress_data):
            ApiClient.update_book(self.current_user_id, book.id, {"current_page": 1})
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
        notes_raw = ApiClient.get_book_progress(self.current_user_id, book.id)
        notes_text = self._format_notes(notes_raw)
        self.view.update_details_page(book, notes_text)
        self.view.go_to_details_tab()

    def _format_notes(self, notes_raw: list) -> str:
        notes_list = []
        for r in notes_raw:
            if r.get("entry_type") in ["note", "quote"]:
                page = r.get("reached_page", "---")
                text = r.get("notes", "")
                prefix = "Цитата" if r.get("entry_type") == "quote" else "Нотатка"
                notes_list.append(f"[{prefix} | Стор. {page}]:\n{text}")
        return "\n\n".join(notes_list) if notes_list else "Нотаток для цієї книги ще немає."

    def auto_save_book_rating(self, index):
        b = self.current_detail_book
        if not b: return
        if ApiClient.update_book(self.current_user_id, b.id, {"rating": index}):
            b.rating = index
            self.refresh_ui()

    def save_quick_notes_from_dashboard(self):
        b = self.current_reading_book
        if not b: return

        text = self.view.get_quick_notes_text()
        if not text: return

        prog_data = {
            "book_id": b.id,
            "reached_page": b.current_page,
            "timestamp": "2026-01-01T00:00:00",
            "entry_type": "note",
            "notes": text
        }
        if ApiClient.add_progress(self.current_user_id, prog_data):
            self.view.show_toast("Нотатку збережено!", "success")
            self.view.clear_quick_notes()

    def archive_book_from_queue(self, book):
        if ApiClient.update_book(self.current_user_id, book.id, {"in_queue": 0}):
            self.view.show_toast(f"Книгу '{book.title}' архівовано", "info")
            self.refresh_ui()

    def drop_book_at_position(self, book_id, pos_x, pos_y):
        # Виправлено: тепер використовує ApiClient
        shelves_raw = ApiClient.get_all_shelves(self.current_user_id)
        shelf_data = next((s for s in shelves_raw if s["id"] == self.current_shelf_id), None)
        if not shelf_data: return

        current_shelf = Shelf(**shelf_data)

        cell_width = current_shelf.card_width + current_shelf.col_spacing
        cell_height = current_shelf.card_height + current_shelf.row_spacing

        col = max(0, (pos_x - current_shelf.padding_left) // cell_width)
        row = max(0, (pos_y - current_shelf.padding_top) // cell_height)

        row = max(0, min(row, current_shelf.row_count - 1))
        col = max(0, min(col, current_shelf.columns_count - 1))

        all_books = [Book(**b) for b in ApiClient.get_all_books(self.current_user_id)]
        shelf_books = [b for b in all_books if b.shelf_id == self.current_shelf_id]

        occupied_book = self.is_cell_occupied(row, col, shelf_books)

        swap_id = None
        if occupied_book and str(occupied_book.id) != str(book_id):
            swap_id = occupied_book.id

        pos_data = {
            "shelf_id": self.current_shelf_id,
            "row": row,
            "col": col,
            "swap_book_id": swap_id
        }

        ApiClient.update_position(self.current_user_id, book_id, pos_data)
        self.refresh_ui()

    def put_selected_book_on_shelf(self):
        book = self.view.get_selected_book_from_list()
        if not book:
            self.view.show_toast("Виберіть книгу для розміщення!", "info")
            return

        shelves_raw = ApiClient.get_all_shelves(self.current_user_id)
        if not shelves_raw:
            self.view.show_toast("Створіть спочатку хоча б одну полицю!", "warning")
            return

        shelf_objects = [Shelf(**s) for s in shelves_raw]

        target_shelf_id = self.view.ask_select_shelf(shelf_objects, f"Куди поставити '{book.title}'?")
        if target_shelf_id:
            target_shelf = next((s for s in shelf_objects if s.id == target_shelf_id), None)
            target_shelf_name = target_shelf.name if target_shelf else "Полиця"

            all_books_raw = ApiClient.get_all_books(self.current_user_id)
            shelf_books = [Book(**b) for b in all_books_raw if b.get("shelf_id") == target_shelf_id]

            free_row, free_col = self.find_first_empty_cell(target_shelf, shelf_books)

            if free_row == -1:
                self.view.show_toast(f"На полиці '{target_shelf_name}' немає вільних місць!", "error")
                return

            pos_data = {
                "shelf_id": target_shelf_id,
                "row": free_row,
                "col": free_col
            }

            if ApiClient.update_position(self.current_user_id, book.id, pos_data):
                self.view.show_toast(f"Книгу успішно додано на полицю '{target_shelf_name}'!", "success")
                self.refresh_ui()
            else:
                self.view.show_toast("Помилка розміщення книги на полиці", "error")

    def find_first_empty_cell(self, shelf: Shelf, shelf_books: list) -> tuple[int, int]:
        for r in range(shelf.row_count):
            for c in range(shelf.columns_count):
                occupied = self.is_cell_occupied(r,c, shelf_books)
                if not occupied:
                    return r, c
        return -1, -1

    @staticmethod
    def is_cell_occupied(row, col, all_books):
        for b in all_books:
            if b.grid_row == row and b.grid_col == col: return b
        return None

    def remove_selected_book_from_shelf(self):
        b = self.current_detail_book
        if not b: return
        pos_data = {"shelf_id": "", "row": -1, "col": -1}
        if ApiClient.update_position(self.current_user_id, b.id, pos_data):
            self.view.go_back()
            self.refresh_ui()

    def delete_book_from_list_tab(self):
        book = self.view.get_selected_book_from_list()
        if not book:
            self.view.show_toast("Виберіть книгу для видалення!", "info")
            return

        if self.view.confirm_action("Видалення книги", f"Ви впевнені, що хочете видалити '{book.title}'?"):
            if ApiClient.delete_book(self.current_user_id, book.id):
                self.refresh_ui()
                self.view.show_toast("Книгу успішно видалено!", "success")
            else:
                self.view.show_toast("Помилка видалення", "error")
#############
#     def export_pure_db(self):
#         if not self.core: return
#         default_filename = f"library_backup_{1}.db"
#         save_path = self.view.ask_save_file_path("Зберегти базу даних", default_filename)
#         if not save_path: return
#
#         success = FileService.backup_database(self.core.db_path, save_path)
#         if success:
#             self.view.show_toast("Базу успішно експортовано!", "success")
#         else:
#             self.view.show_toast("Помилка при експорті бази даних!", "error")
# ###################
#     def import_pure_db_and_download_covers(self):
#         if not self.core: return
#         file_path = self.view.ask_open_file_path("Відкрити базу даних")
#         if not file_path: return
#
#         if self.view.confirm_action("Відновлення бази", "Поточна база буде перезаписана. Продовжити?"):
#             success = FileService.restore_database(file_path, self.core.db_path)
#
#             if success:
#                 try:
#
#                     self.shelf_repo = ShelfRepository(self.core)
#                     shelves = self.shelf_repo.get_all_shelves()
#
#                     if shelves:
#                         shelf_ids = [s.id for s in shelves]
#                         if self.current_shelf_id not in shelf_ids:
#                             self.current_shelf_id = shelves[0].id
#                             SessionManager.save_current_shelf(self.current_shelf_id)
#                     else:
#                         self.current_shelf_id = ""
#                         SessionManager.save_current_shelf("")
#
#                     all_books = self.book_repo.get_all_books()
#                     downloaded_count = 0
#
#                     for book in all_books:
#                         if not FileService.file_exists(book.local_cover_path):
#                             if book.cover_url and book.cover_url.strip():
#                                 new_local_path = FileService.download_cover(book.cover_url, str(book.id))
#
#                                 if FileService.file_exists(new_local_path):
#                                     self.book_repo.update_local_cover_path(book.id, new_local_path)
#                                     downloaded_count += 1
#
#                     self.refresh_ui()
#                     self.view.show_toast(f"Імпорт успішний! Завантажено обкладинок: {downloaded_count}", "success")
#
#                 except Exception as e:
#                     logger.error(f"Помилка завантаження обкладинок: {e}")
#                     self.view.show_toast("Базу відновлено, але помилка з обкладинками", "error")
#             else:
#                 self.view.show_toast("Помилка імпорту бази даних!", "error")

    # def calculate_statistics(self):
    #     if not self.progress_repo: return
    #     try:
    #         stats = self.progress_repo.get_statistics_data()
    #         self.view.update_statistics_display(*stats)
    #     except Exception as e:
    #         logger.error(f"Помилка статистики: {e}")

    def switch_shelf(self, shelf_id: str):
        self.current_shelf_id = shelf_id
        FileService.save_session({
            "user_id": self.current_user_id,
            "username": self.current_username,
            "current_shelf_id": shelf_id
        })

        shelves_raw = ApiClient.get_all_shelves(self.current_user_id)
        selected_shelf = next((Shelf(**s) for s in shelves_raw if s["id"] == shelf_id), None)
        if selected_shelf:
            self.view.set_current_shelf_title(selected_shelf.name)

        self.refresh_ui()

    def handle_create_shelf_from_overlay(self):
        new_shelf_data = {
            "name": "Нова полиця",
            "row_count": 4,
            "columns_count": 7
        }
        created = ApiClient.create_shelf(self.current_user_id, new_shelf_data)
        if created:
            self.view.show_toast("Нову полицю створено!", "success")
            self.refresh_ui()
            return Shelf(**created)
        self.view.show_toast("Помилка створення полиці", "error")
        return None

    def handle_delete_shelf_from_overlay(self, shelf_id: str):
        if ApiClient.delete_shelf(self.current_user_id, shelf_id):
            self.view.show_toast("Полицю успішно видалено", "info")
            if self.current_shelf_id == shelf_id:
                self.current_shelf_id = None
            self.refresh_ui()
            return True
        return False


    def handle_select_shelf_view(self):
        shelves = ApiClient.get_all_shelves(self.current_user_id)
        shelf_objects = [Shelf(**s) for s in shelves]

        shelf_id = self.view.ask_select_shelf(
            shelf_objects,
            "Керування полицями",
            create_cb=self.handle_create_shelf_from_overlay,
            delete_cb=self.handle_delete_shelf_from_overlay
        )
        if shelf_id:
            self.switch_shelf(shelf_id)

    def handle_open_shelf_settings(self):
        shelves = ApiClient.get_all_shelves(self.current_user_id)
        current = next((Shelf(**s) for s in shelves if s["id"] == self.current_shelf_id), None)
        if not current: return

        def on_live_changed(updated_shelf: Shelf):
            update_data = {
                "name": updated_shelf.name,
                "columns_count": updated_shelf.columns_count,
                "row_count": updated_shelf.row_count,
                "bg_image_path": updated_shelf.bg_image_path
            }
            ApiClient.update_shelf(self.current_user_id, current.id, update_data)
            self.refresh_ui()

        self.view.shelf_settings_overlay.open_settings(current, on_live_changed)

    def handle_shelf_resize_and_relocate(self, shelf_id: str, new_rows: int, new_cols: int):
        # Виправлено: тепер використовує ApiClient замість локальної бази
        all_books = [Book(**b) for b in ApiClient.get_all_books(self.current_user_id)]
        shelf_books = [b for b in all_books if b.shelf_id == shelf_id]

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
                        ApiClient.update_position(self.current_user_id, book.id,
                                                  {"shelf_id": shelf_id, "row": r, "col": c})
                        book.grid_row = r
                        book.grid_col = c
                        valid_books.append(book)
                        found_slot = True
                        break
                if found_slot:
                    break

            if not found_slot:
                ApiClient.update_position(self.current_user_id, book.id, {"shelf_id": "", "row": -1, "col": -1})
