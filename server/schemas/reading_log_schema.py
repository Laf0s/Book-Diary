from datetime import datetime
from pydantic import BaseModel, NonNegativeInt, ConfigDict, Field


class ReadingLogBase(BaseModel):
    reached_page: NonNegativeInt = Field(..., description="Сторінка, на якій зупинився користувач")
    timestamp: datetime | None = None


class ReadingLogCreate(ReadingLogBase):
    book_id: str = Field(..., min_length=1)


class ReadingLogResponse(ReadingLogCreate):
    id: str
    pages_read_delta: NonNegativeInt

    model_config = ConfigDict(from_attributes=True)