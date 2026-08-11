from fastapi import APIRouter, Depends, HTTPException, status, Header
from db.repository import DatabaseCore, ShelfRepository
from schemas.shelf_schema import ShelfCreate, ShelfUpdate, ShelfResponse
from core.config import settings
import uuid


router = APIRouter(prefix="/shelves", tags=["Shelves"])


def get_shelf_repo() -> ShelfRepository:
    core = DatabaseCore(settings.DB_NAME)
    return ShelfRepository(core)


@router.post("/", response_model=ShelfResponse, status_code=status.HTTP_201_CREATED)
def add_shelf(
        shelf: ShelfCreate,
        user_id: str = Header(alias="User-Id"),
        repo: ShelfRepository = Depends(get_shelf_repo)
):
    shelf_id = str(uuid.uuid4())
    shelf_data = shelf.model_dump()
    shelf_data["id"] = shelf_id
    success = repo.add_shelf(shelf_data, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не вдалося створити полицю"
        )

    created_shelf = repo.get_shelf_by_id(shelf_id, user_id)
    if not created_shelf:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Полицю збережено, але не вдалося отримати її дані"
        )
    return created_shelf


@router.get("/", response_model=list[ShelfResponse])
def get_shelves(
        user_id: str = Header(alias="User-Id"),
        repo: ShelfRepository = Depends(get_shelf_repo)
):
    return repo.get_all_shelves(user_id)


@router.get("/{shelf_id}", response_model=ShelfResponse)
def get_shelf(
        shelf_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: ShelfRepository = Depends(get_shelf_repo)
):
    shelf = repo.get_shelf_by_id(shelf_id, user_id)
    if not shelf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Полицю не знайдено")
    return shelf


@router.patch("/{shelf_id}", response_model=ShelfResponse)
def update_shelf(
        shelf_id: str,
        shelf_data: ShelfUpdate,
        user_id: str = Header(alias="User-Id"),
        repo: ShelfRepository = Depends(get_shelf_repo)
):
    update_dict = shelf_data.model_dump(exclude_unset=True)
    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано жодного поля для оновлення"
        )

    existing_shelf = repo.get_shelf_by_id(shelf_id, user_id)
    if not existing_shelf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Полицю не знайдено")

    repo.update_shelf(shelf_id, update_dict, user_id)

    updated_shelf = repo.get_shelf_by_id(shelf_id, user_id)
    return updated_shelf


@router.delete("/{shelf_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_shelf(
        shelf_id: str,
        user_id: str = Header(alias="User-Id"),
        repo: ShelfRepository = Depends(get_shelf_repo)
):
    existing_shelf = repo.get_shelf_by_id(shelf_id, user_id)
    if not existing_shelf:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Полицю не знайдено")

    repo.delete_shelf(shelf_id, user_id)