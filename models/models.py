import uuid
from dataclasses import dataclass, field
from datetime import date
from math import ceil


@dataclass
class Book:
    title: str
    authors: str
    page_count: int
    description: str = ""
    publisher: str = ""
    language: str = ""
    isbn: str = ""
    published_year: str = ""
    genres: str = ""
    cover_url: str = ""
    local_cover_path: str = ""
    rating: int = 0
    google_id: str = ""
    grid_row:int  = 0
    grid_col:int = 0

    current_page: int = 0

    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def page_progress_percent(self) -> float:
        if self.page_count > 0:
            return ceil((self.current_page / self.page_count) * 100)
        return 0.0


@dataclass
class DailyProgress:
    book_id: str
    reached_page: int = 0

    date_logged: date = field(default_factory=date.today)
    notes: str = ""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))