from fastapi import APIRouter, Depends, HTTPException, status, Header
import uuid

from server.db.connection import DatabaseCore
from server.db.repository.book_repository import BookRepository
from server.db.repository.reading_log_repository import ReadingLogRepository
from server.schemas.reading_log_schema import ReadingLogCreate, ReadingLogResponse
from server.core.config import settings

router = APIRouter(prefix="/reading-logs", tags=["Reading logs"],)

def get_reading_log_repo() -> ReadingLogRepository:
    return ReadingLogRepository(DatabaseCore(str(settings.db_path)))


def get_book_repo() -> BookRepository:
    return BookRepository(DatabaseCore(str(settings.db_path)))


@router.post("/", response_model=ReadingLogResponse, status_code=status.HTTP_201_CREATED)
def add_reading_log(
        data: ReadingLogCreate,
        user_id: str = Header(alias="User-Id"),
        l_repo: ReadingLogRepository = Depends(get_reading_log_repo),
        b_repo: BookRepository = Depends(get_book_repo)
):
    book = b_repo.get_book_by_id(data.book_id, user_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    entry_id = str(uuid.uuid4())
    reading_log_data = data.model_dump()
    reading_log_data["id"] = entry_id

    success = l_repo.add_log(reading_log_data, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Не вдалося зберегти запис")

    created_entry = l_repo.get_log_by_id(entry_id, user_id)
    return created_entry


@router.get("/book/{book_id}", response_model=list[ReadingLogResponse])
def get_reading_logs_by_book_id(
        book_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: ReadingLogRepository = Depends(get_reading_log_repo)
):
    return repo.get_logs_by_book(book_id, user_id)