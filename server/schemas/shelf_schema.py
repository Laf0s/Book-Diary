from pydantic import BaseModel, ConfigDict, PositiveInt, NonNegativeInt, Field


class ShelfBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    bg_image_path: str = ""
    columns_count: PositiveInt = 4
    row_count: PositiveInt = 7


class ShelfCreate(ShelfBase):
    padding_top: NonNegativeInt = 50
    padding_bottom: NonNegativeInt = 50
    padding_left: NonNegativeInt = 40
    padding_right: NonNegativeInt = 30
    row_spacing: NonNegativeInt = 45
    col_spacing: NonNegativeInt = 25
    card_width: PositiveInt = 110
    card_height: PositiveInt = 140


class ShelfSummaryResponse(ShelfBase):
    id: str

    model_config = ConfigDict(from_attributes=True)


class ShelfDetailResponse(ShelfSummaryResponse):
    padding_top: NonNegativeInt
    padding_bottom: NonNegativeInt
    padding_left: NonNegativeInt
    padding_right: NonNegativeInt
    row_spacing: NonNegativeInt
    col_spacing: NonNegativeInt
    card_width: PositiveInt
    card_height: PositiveInt


class ShelfUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    bg_image_path: str | None = None
    columns_count: PositiveInt | None = None
    row_count: PositiveInt | None = None
    padding_top: NonNegativeInt | None = None
    padding_bottom: NonNegativeInt | None = None
    padding_left: NonNegativeInt | None = None
    padding_right: NonNegativeInt | None = None
    row_spacing: NonNegativeInt | None = None
    col_spacing: NonNegativeInt | None = None
    card_width: PositiveInt | None = None
    card_height: PositiveInt | None = None