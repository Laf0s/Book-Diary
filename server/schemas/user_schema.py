from pydantic import BaseModel, ConfigDict

class UserBase(BaseModel):
    username: str

class UserRegister(UserBase):
    password: str

class UserLogin(UserBase):
    password: str

class UserResponse(UserBase):
    id: str
    username: str

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    username: str | None = None
    password: str | None = None