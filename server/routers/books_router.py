from fastapi import APIRouter, Depends, HTTPException, status, Header
import uuid

from server.db.connection import DatabaseCore
from server.db.repository.book_repository import BookRepository
from server.schemas.book_schema import BookCreate, BookSummaryResponse, BookDetailResponse, BookUpdate, BookPositionUpdate
from server.core.config import settings

router = APIRouter(prefix="/books", tags=["Books"])

def get_book_repo() -> BookRepository:
    return BookRepository(DatabaseCore(str(settings.db_path)))

@router.post("/", response_model=BookDetailResponse, status_code=status.HTTP_201_CREATED)
def add_book(book: BookCreate, user_id: str = Header(alias="User-Id"), repo: BookRepository = Depends(get_book_repo)):
    book_id = book.id or str(uuid.uuid4())
    book_data = book.model_dump()
    book_data["id"] = book_id

    success = repo.add_book(book_data, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не вдалося додати книгу"
        )

    created_book = repo.get_book_by_id(book_id, user_id)

    if not created_book:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Книгу збережено, але не вдалося отримати її дані з бази"
        )

    return created_book

@router.get("/", response_model=list[BookSummaryResponse])
def get_books(
        user_id: str = Header(alias="User-Id"),
        repo: BookRepository = Depends(get_book_repo)
):
    books = repo.get_all_books(user_id)
    return books

@router.patch("/{book_id}", response_model=BookDetailResponse)
def update_book(
        book_id: str,
        book_data: BookUpdate,
        user_id: str = Header(alias="User-Id"),
        repo: BookRepository = Depends(get_book_repo)
):
    update_dict = book_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано жодного поля для оновлення"
        )

    existing_book = repo.get_book_by_id(book_id, user_id)
    if not existing_book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    client_provided_time = "last_interaction" in update_dict

    interactive_fields = {"current_page", "status"}
    should_update_server_time = any(field in update_dict for field in interactive_fields) and not client_provided_time

    repo.update_book_fields(book_id, update_dict, user_id, update_interaction=should_update_server_time)

    updated_book = repo.get_book_by_id(book_id, user_id)
    return updated_book


@router.put("/{book_id}/position")
def update_book_position(
        book_id: str,
        position_data: BookPositionUpdate,
        user_id: str = Header(alias="User-Id"),
        repo: BookRepository = Depends(get_book_repo)
):
    existing_book = repo.get_book_by_id(book_id, user_id)
    if not existing_book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    repo.update_book_position(
        book_id=book_id,
        shelf_id=position_data.shelf_id,
        row=position_data.row,
        col=position_data.col,
        user_id=user_id,
        old_row=position_data.old_row,
        old_col=position_data.old_col,
        swap_book_id=position_data.swap_book_id
    )
    return {"status": "success"}


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: str, user_id: str = Header(alias="User-Id"), repo: BookRepository = Depends(get_book_repo)):
    existing_book = repo.get_book_by_id(book_id, user_id)
    if not existing_book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    repo.delete_book(book_id, user_id)
