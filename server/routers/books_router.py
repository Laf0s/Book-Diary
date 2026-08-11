from fastapi import APIRouter, Depends, HTTPException, status, Header
from db.repository import DatabaseCore, BookRepository
from schemas.book_schema import BookCreate, BookResponse, BookUpdate, BookPositionUpdate
from core.config import settings
import uuid

router = APIRouter(prefix="/books", tags=["Books"])


def get_book_repo() -> BookRepository:
    return BookRepository(DatabaseCore(settings.DB_NAME))


@router.post("/", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
def add_book(book: BookCreate, user_id: str = Header(alias="User-Id"), repo: BookRepository = Depends(get_book_repo)):
    book_id = str(uuid.uuid4())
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


@router.get("/", response_model=list[BookResponse])
def get_books(
        user_id: str = Header(alias="User-Id"),
        repo: BookRepository = Depends(get_book_repo)
):
    books = repo.get_all_books(user_id)
    return books

@router.get("/shelf/{shelf_id}", response_model=list[BookResponse])
def get_books_on_shelf(
        shelf_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: BookRepository = Depends(get_book_repo)
):
    books = repo.get_books_by_shelf(shelf_id, user_id)
    return books


@router.patch("/{book_id}", response_model=BookResponse)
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

    repo.update_book_fields(book_id, update_dict, user_id)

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
