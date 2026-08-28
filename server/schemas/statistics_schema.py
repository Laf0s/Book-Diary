from datetime import date
from pydantic import BaseModel, NonNegativeInt, ConfigDict, Field, NonNegativeFloat

from server.schemas.book_schema import ReadingStatus


class DailyReadingActivity(BaseModel):
    date: date
    pages_read: NonNegativeInt
    book_ids: list[str] = Field(default_factory=list)


class ReadingGoal(BaseModel):
    target_books: NonNegativeInt = 0
    target_pages: NonNegativeInt = 0
    completed_books: NonNegativeInt = 0
    completed_pages: NonNegativeInt = 0
    books_progress_percent: float = Field(default=0.0, ge=0, le=100)
    pages_progress_percent: float = Field(default=0.0, ge=0, le=100)


class StatisticsResponse(BaseModel):
    total_books_read: NonNegativeInt
    total_pages_read: NonNegativeInt
    total_reading_days: NonNegativeInt

    avg_pages_per_day: NonNegativeFloat = 0.0
    avg_days_per_book: NonNegativeFloat = 0.0

    current_streak_days: NonNegativeInt
    longest_streak_days: NonNegativeInt

    reading_calendar: list[DailyReadingActivity] = Field(default_factory=list)

    books_by_status: dict[ReadingStatus, NonNegativeInt] = Field(
        default_factory=dict
    )

    books_by_format: dict[str, NonNegativeInt] = Field(default_factory=dict)

    yearly_goal: ReadingGoal | None = None
    monthly_goal: ReadingGoal | None = None

    model_config = ConfigDict(from_attributes=True)