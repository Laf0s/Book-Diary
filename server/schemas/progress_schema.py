from enum import Enum
from pydantic import BaseModel, NonNegativeInt, ConfigDict

class EntryType(str, Enum):
    PROGRESS = "progress"
    NOTE = "note"
    QUOTE = "quote"

class ProgressBase(BaseModel):
    reached_page: NonNegativeInt
    timestamp: str
    entry_type: EntryType = EntryType.PROGRESS
    notes: str = ""

class ProgressCreate(ProgressBase):
    id: str
    book_id: str

class ProgressUpdate(BaseModel):
    notes: str | None = None
    entry_type: EntryType | None = None

class ProgressResponse(ProgressBase):
    id: str
    book_id: str

    model_config = ConfigDict(from_attributes=True)