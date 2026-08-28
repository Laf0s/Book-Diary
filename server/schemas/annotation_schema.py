from enum import Enum
from datetime import datetime
from pydantic import BaseModel, NonNegativeInt, ConfigDict, Field


class AnnotationType(str, Enum):
    NOTE = "note"
    QUOTE = "quote"


class AnnotationBase(BaseModel):
    reached_page: NonNegativeInt = Field(..., description="Сторінка, якої стосується запис")
    text: str = Field(..., min_length=1, description="Текст нотатки або цитати")
    entry_type: AnnotationType
    timestamp: datetime | None = None


class AnnotationCreate(AnnotationBase):
    book_id: str = Field(..., min_length=1)


class AnnotationUpdate(BaseModel):
    text: str | None = Field(default=None, min_length=1)
    entry_type: AnnotationType | None = None
    reached_page: NonNegativeInt | None = None


class AnnotationResponse(AnnotationCreate):
    id: str

    model_config = ConfigDict(from_attributes=True)