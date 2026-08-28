from fastapi import APIRouter, Depends, HTTPException, status, Header
import uuid

from server.db.connection import DatabaseCore
from server.db.repository.annotation_repository import AnnotationRepository
from server.db.repository.book_repository import BookRepository
from server.schemas.annotation_schema import AnnotationCreate, AnnotationUpdate, AnnotationResponse
from server.core.config import settings


router = APIRouter(prefix="/annotations", tags=["Annotations"])


def get_annotation_repo() -> AnnotationRepository:
    return AnnotationRepository(DatabaseCore(str(settings.db_path)))


def get_book_repo() -> BookRepository:
    return BookRepository(DatabaseCore(str(settings.db_path)))


@router.post("/", response_model=AnnotationResponse, status_code=status.HTTP_201_CREATED)
def add_annotation(
        data: AnnotationCreate,
        user_id: str = Header(alias="User-Id"),
        a_repo: AnnotationRepository = Depends(get_annotation_repo),
        b_repo: BookRepository = Depends(get_book_repo)
):
    book = b_repo.get_book_by_id(data.book_id, user_id)
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Книгу не знайдено")

    entry_id = str(uuid.uuid4())
    annotation_data = data.model_dump()
    annotation_data["id"] = entry_id

    success = a_repo.add_annotation(annotation_data, user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Не вдалося зберегти запис")

    created_entry = a_repo.get_annotation_by_id(entry_id, user_id)
    return created_entry


@router.get("/book/{book_id}", response_model=list[AnnotationResponse])
def get_notes(
        book_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: AnnotationRepository = Depends(get_annotation_repo)
):
    return repo.get_annotations_by_book(book_id, user_id)


@router.patch("/{entry_id}", response_model=AnnotationResponse)
def update_annotation(
        entry_id: str,
        update_data: AnnotationUpdate,
        user_id: str = Header(alias="User-Id"),
        repo: AnnotationRepository = Depends(get_annotation_repo)
):
    update_dict = update_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано жодного поля для оновлення"
        )

    existing_entry = repo.get_annotation_by_id(entry_id, user_id)
    if not existing_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Запис не знайдено")

    repo.update_annotation_fields(entry_id, update_dict, user_id)

    updated_entry = repo.get_annotation_by_id(entry_id, user_id)
    return updated_entry


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_annotation(
        entry_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: AnnotationRepository = Depends(get_annotation_repo)
):
    existing_entry = repo.get_annotation_by_id(entry_id, user_id)
    if not existing_entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Запис не знайдено")

    repo.delete_annotation(entry_id, user_id)