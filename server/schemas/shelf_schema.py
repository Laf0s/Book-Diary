from pydantic import BaseModel, ConfigDict

class ShelfBase(BaseModel):
    name: str
    bg_image_path: str = ""
    columns_count: int = 4
    row_count: int = 7
    padding_top: int = 50
    padding_bottom: int = 50
    padding_left: int = 40
    padding_right: int = 30
    row_spacing: int = 45
    col_spacing: int = 25
    card_width: int = 110
    card_height: int = 140

class ShelfCreate(ShelfBase):
    id: str

class ShelfResponse(ShelfBase):
    id: str

    model_config = ConfigDict(from_attributes=True)

class ShelfUpdate(BaseModel):
    name: str | None = None
    bg_image_path: str | None = None
    columns_count: int | None = None
    row_count: int | None = None
    padding_top: int | None = None
    padding_bottom: int | None = None
    padding_left: int | None = None
    padding_right: int | None = None
    row_spacing: int | None = None
    col_spacing: int | None = None
    card_width: int | None = None
    card_height: int | None = None