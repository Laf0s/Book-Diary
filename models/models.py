import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


@dataclass
class Book:
    title: str
    authors: str
    page_count: int

    series: str = ""
    translators: str = ""
    description: str = ""
    publisher: str = ""
    language: str = ""
    isbn: str = ""
    published_year: str = ""
    genres: str = ""
    cover_url: str = ""
    local_cover_path: str = ""
    google_id: str = ""
    info_link: str = ""
    author_info: str = ""
    last_interaction: str = ""
    in_queue: int = 1
    read_count: int = 0

    rating: int = 0
    current_page: int = 0

    shelf_id: str = ""
    grid_row: int = -1
    grid_col: int = -1

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

    @property
    def page_progress_percent(self) -> float:
        if self.page_count > 0:
            return round((self.current_page / self.page_count) * 100, 1)
        return 0.0

    def __str__(self) -> str:
        display_id = self.google_id if self.google_id else "Немає"
        id_label = "Моя унікальна ID" if display_id.isdigit() else "Google ID"

        safe_desc = (self.description or "")[:1000]
        safe_author_info = (self.author_info or "")[:1000]
        safe_last_int = self.last_interaction if self.last_interaction else "Ще не було дій"
        status_queue = "Так" if self.in_queue else "Ні (В архіві)"

        return (
            f"Книга: {self.title}\n"
            f"  ▪ Автор(и):        {self.authors}\n"
            f"  ▪ Перекладач(і):   {self.translators if self.translators else 'Не вказано'}\n"
            f"  ▪ Видавництво:     {self.publisher}\n"
            f"  ▪ Рік видання:     {self.published_year if self.published_year else 'Не вказано'}\n"
            f"  ▪ Серія:           {self.series if self.series else 'Поза серією'}\n"
            f"  ▪ Жанр/Категорії:  {self.genres}\n"
            f"  ▪ Сторінок:        {self.page_count}\n"
            f"  ▪ Мова:            {(self.language or '').upper()}\n"
            f"  ▪ ISBN:            {self.isbn if self.isbn else 'Немає'}\n"
            f"  ▪ {id_label}: {display_id}\n"
            f"  ▪ Посилання:       {self.info_link}\n"
            f"  ▪ Обкладинка:      {self.cover_url if self.cover_url else 'Немає'}\n"
            f"  ▪ В черзі:         {status_queue}\n"
            f"  ▪ Разів прочитано: {self.read_count}\n"
            f"  ▪ Остання дія:     {safe_last_int}\n"
            f"  ▪ Анотація:        {safe_desc}...\n"
            f"  ▪ Про автора:      {safe_author_info}...\n"
        )

class EntryType(Enum):
    PROGRESS = "progress"
    NOTE = "note"
    QUOTE = "quote"

@dataclass
class DailyProgress:
    book_id: str
    reached_page: int = 0

    notes: str = ""
    entry_type: str = EntryType.PROGRESS.value

    timestamp: datetime = field(default_factory=datetime.now)

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])

@dataclass
class Shelf:
    name: str
    bg_image_path: str = ""

    columns_count: int = 7
    row_count: int = 4
    padding_top: int = 50
    padding_bottom: int = 50
    padding_left: int = 40
    padding_right: int = 30
    row_spacing: int = 45
    col_spacing: int = 25

    card_width: int = 110
    card_height: int = 140

    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])