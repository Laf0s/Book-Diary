from pydantic import BaseModel, NonNegativeInt, ConfigDict, Field, HttpUrl
from enum import Enum


class ReadingStatus(str, Enum):
    PLANNED = "planned"
    READING = "reading"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class BookFormat(str, Enum):
    PAPERBACK = "paperback"
    HARDCOVER = "hardcover"
    EBOOK = "ebook"
    AUDIOBOOK = "audiobook"


class BookBase(BaseModel):
    title: str = Field(..., min_length=1, description="Назва книги обов'язкова")
    authors: str = ""
    google_id: str = ""
    isbn: str = ""
    translators: str = ""
    publisher: str = ""
    published_year: str = ""
    description: str = ""
    genres: str = ""
    page_count: NonNegativeInt = 0
    language: str = ""
    cover_url: HttpUrl | None = None
    info_link: HttpUrl | None = None
    series: str = ""
    author_info: str = ""
    format: BookFormat = BookFormat.PAPERBACK

class BookCreate(BookBase):
    id: str | None = None
    status: ReadingStatus = ReadingStatus.PLANNED
    local_cover_path: str = ""
    last_interaction: str | None = None


class BookSummaryResponse(BaseModel):
    id: str
    title: str
    authors: str
    cover_url: HttpUrl | None = None
    local_cover_path: str
    page_count: int
    current_page: int
    rating: int
    in_queue: int
    read_count: int
    last_interaction: str | None = None
    format: BookFormat
    status: ReadingStatus
    shelf_id: str

    model_config = ConfigDict(from_attributes=True)


class BookDetailResponse(BookBase):
    id: str
    local_cover_path: str
    rating: int | None = Field(default=None, ge=0, le=5)
    current_page: int
    last_interaction: str | None = None
    in_queue: int
    read_count: int
    status: ReadingStatus
    shelf_id: str
    model_config = ConfigDict(from_attributes=True)


class BookUpdate(BaseModel):
    local_cover_path: str | None = None
    rating: int | None = Field(default=None, ge=0, le=5)
    current_page: NonNegativeInt | None = None
    in_queue: int | None = None
    read_count: NonNegativeInt | None = None
    format: BookFormat | None = None
    status: ReadingStatus | None = None
    last_interaction: str | None = None


class BookPositionUpdate(BaseModel):
    shelf_id: str
    row: NonNegativeInt
    col: NonNegativeInt
    old_row: NonNegativeInt | None = None
    old_col: NonNegativeInt | None = None
    swap_book_id: str | None = None


class GlobalBookResponse(BookBase):
    id: str

    model_config = ConfigDict(from_attributes=True)