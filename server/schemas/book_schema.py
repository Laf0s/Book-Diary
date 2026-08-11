from pydantic import BaseModel, NonNegativeInt, ConfigDict

class BookBase(BaseModel):
    title: str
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
    cover_url: str = ""
    info_link: str = ""
    series: str = ""
    author_info: str = ""

class BookCreate(BookBase):
    id: str

class BookResponse(BookBase):
    id: str
    local_cover_path: str
    rating: int
    current_page: int
    last_interaction: str
    in_queue: int
    read_count: int

    model_config = ConfigDict(from_attributes=True)

class BookUpdate(BaseModel):
    local_cover_path: str | None = None
    rating: int | None = None
    current_page: NonNegativeInt | None = None
    in_queue: int | None = None
    read_count: int | None = None

class BookPositionUpdate(BaseModel):
    shelf_id: str
    row: int
    col: int
    old_row: int | None = None
    old_col: int | None = None
    swap_book_id: str | None = None