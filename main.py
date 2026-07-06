import os
import requests
from google_api import GoogleBooksService
from models.models import Book, DailyProgress
from database import DatabaseManager


def download_cover(url: str, book_id: str) -> str:
    if not url:
        return ""

    os.makedirs("covers", exist_ok=True)
    filepath = f"covers/{book_id}.jpg"

    try:
        response = requests.get(url)
        response.raise_for_status()
        with open(filepath, 'wb') as file:
            file.write(response.content)
        return filepath
    except Exception as e:
        print(f"Не вдалося завантажити обкладинку: {e}")
        return ""


def main():
    db = DatabaseManager("my_library.db")
    api = GoogleBooksService()

    search_query = input("Введи назву книги для пошуку: ")
    print("Шукаю в інтернеті...\n")

    books_data = api.search_book(search_query)

    if not books_data:
        print("На жаль, нічого не знайдено.")
        return

    print("езультати пошуку")
    temp_books = []

    for i, data in enumerate(books_data, 1):
        book = Book(
            title=data['title'], authors=data['authors'], page_count=data['page_count'],
            description=data['description'], publisher=data['publisher'],
            language=data['language'], isbn=data['isbn'],
            published_year=data['published_year'], genres=data['genres'],
            cover_url=data['cover_url'], google_id=data['google_id']
        )
        temp_books.append(book)

        print(f"[{i}] {book.title} | {book.authors} ({book.published_year}) - {book.publisher}")

    choice = input("\nВведи номер книги, яку хочеш додати в бібліотеку (або 0 для виходу): ")
    if choice.isdigit() and 1 <= int(choice) <= len(temp_books):
        selected_book = temp_books[int(choice) - 1]

        print("\nЗавантажую обкладинку...")
        local_path = download_cover(selected_book.cover_url, selected_book.id)
        selected_book.local_cover_path = local_path

        print("Зберігаю в базу даних...")
        db.add_book(selected_book)
        print(f"Книгу '{selected_book.title}' успішно додано!")

        pages = int(input("\nСкільки сторінок ти вже прочитав? (Введи 0, якщо ще не починав): "))
        if pages > 0:
            progress = DailyProgress(book_id=selected_book.id, reached_page=pages, notes="Початок читання")
            db.add_progress(progress)

            selected_book.current_page = pages
            print(f"Прогрес збережено: {selected_book.page_progress_percent}% прочитано.")
    else:
        print("Скасовано.")

    print("\nПоточна бібліотека (з Бази Даних)")
    saved_books = db.get_all_books()
    for b in saved_books:
        print(f"- {b.title} ({b.page_progress_percent}%). Обкладинка: {b.local_cover_path}")


if __name__ == "__main__":
    main()