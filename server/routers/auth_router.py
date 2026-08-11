from fastapi import APIRouter, HTTPException, status, Header, Depends
from db.repository import AuthManager, DatabaseCore
from core.config import settings
from schemas.user_schema import UserRegister, UserLogin, UserResponse, UserUpdate

router = APIRouter(prefix="/auth", tags=["Auth"])

# Залежність (Dependency), яка гарантує, що база створюється ТІЛЬКИ під час запиту
def get_auth_manager() -> AuthManager:
    core = DatabaseCore(settings.DB_NAME)
    return AuthManager(core)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, auth_manager: AuthManager = Depends(get_auth_manager)):
    user_id = auth_manager.register(user_data.username, user_data.password)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Користувач з таким іменем вже існує"
        )

    return {"id": user_id, "username": user_data.username}


@router.post("/login", response_model=UserResponse)
def login(user_data: UserLogin, auth_manager: AuthManager = Depends(get_auth_manager)):
    user_id = auth_manager.login(user_data.username, user_data.password)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невірне ім'я користувача або пароль"
        )

    return {"id": user_id, "username": user_data.username}


@router.patch("/user", response_model=UserResponse)
def update_user(
        update_data: UserUpdate,
        user_id: str = Header(alias="User-Id"),
        auth_manager: AuthManager = Depends(get_auth_manager)
):
    update_dict = update_data.model_dump(exclude_unset=True)

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не передано жодного поля для оновлення"
        )

    success = auth_manager.update_user(user_id, update_dict)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Не вдалося оновити дані. Можливо, це ім'я користувача вже зайняте."
        )

    updated_user = auth_manager.get_user(user_id)
    if not updated_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Користувача не знайдено")

    return updated_user


@router.delete("/user", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
        user_id: str = Header(alias="User-Id"),
        auth_manager: AuthManager = Depends(get_auth_manager)
):
    existing_user = auth_manager.get_user(user_id)
    if not existing_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Користувача не знайдено")

    success = auth_manager.delete_user(user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Не вдалося видалити користувача"
        )