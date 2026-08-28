from fastapi import APIRouter, HTTPException, status, Header, Depends

from server.db.connection import DatabaseCore
from server.db.repository.statistics_repository import StatisticsRepository
from server.core.config import settings
from server.schemas.statistics_schema import DailyReadingActivity, ReadingGoal, StatisticsResponse

router = APIRouter(prefix="/statistics", tags=["Statistics"])

def get_statistics() -> StatisticsRepository:
    core = DatabaseCore(str(settings.db_path))
    return StatisticsRepository(core)


@router.get("/user", response_model=StatisticsResponse)
def get_user_statistics(
        user_id: str = Header(alias="User-Id"),
        statistics_repo: StatisticsRepository = Depends(get_statistics)
):
    stats = statistics_repo.get_user_statistics(user_id)
    if not stats:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Статистика не знайдена")

    return stats