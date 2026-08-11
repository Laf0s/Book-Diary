from fastapi import APIRouter, Depends, HTTPException, status, Header
from db.repository import DatabaseCore, ProgressRepository, BookRepository
from schemas.progress_schema import ProgressCreate, ProgressUpdate, ProgressResponse
from core.config import settings
import uuid

router = APIRouter(prefix="/progress", tags=["Progress"])


def get_progress_repo() -> ProgressRepository:
    return ProgressRepository(DatabaseCore(settings.DB_NAME))


def get_book_repo() -> BookRepository:
    return BookRepository(DatabaseCore(settings.DB_NAME))


@router.post("/", response_model=ProgressResponse, status_code=status.HTTP_201_CREATED)
def add_progress(
        data: ProgressCreate,
        user_id: str = Header(alias="User-Id"),
        p_repo: ProgressRepository = Depends(get_progress_repo),
        b_repo: BookRepository = Depends(get_book_repo)
):
    book = b_repo.get_book_by_id(data.book_id, user_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    entry_id = str(uuid.uuid4())
    progress_data = data.model_dump()
    progress_data["id"] = entry_id

    success = p_repo.add_progress(progress_data, book["page_count"], user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Не вдалося зберегти запис")

    created_entry = p_repo.get_progress_by_id(entry_id, user_id)
    return created_entry


@router.get("/book/{book_id}", response_model=list[ProgressResponse])
def get_notes(
        book_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: ProgressRepository = Depends(get_progress_repo)
):
    return repo.get_book_notes(book_id, user_id)


@router.patch("/{entry_id}", response_model=ProgressResponse)
def update_progress(
        entry_id: str,
        update_data: ProgressUpdate,
        user_id: str = Header(alias="User-Id"),
        repo: ProgressRepository = Depends(get_progress_repo)
):
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано жодного поля для оновлення"
        )

    existing_entry = repo.get_progress_by_id(entry_id, user_id)
    if not existing_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Запис не знайдено")

    repo.update_progress_fields(entry_id, update_dict, user_id)

    updated_entry = repo.get_progress_by_id(entry_id, user_id)
    return updated_entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_progress(
        entry_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: ProgressRepository = Depends(get_progress_repo)
):
    existing_entry = repo.get_progress_by_id(entry_id, user_id)
    if not existing_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Запис не знайдено")

    repo.delete_progress(entry_id, user_id)