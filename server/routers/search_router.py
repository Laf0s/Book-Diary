from fastapi import APIRouter, Depends, Query, HTTPException, status
import logging

from server.db.connection import DatabaseCore
from server.db.repository.catalog_repository import GlobalCatalogRepository
from server.services.ksd_api import KsdBooksService
from server.core.config import settings
from server.schemas.book_schema import GlobalBookResponse

logger = logging.getLogger(__name__)


router = APIRouter(prefix="/search", tags=["Global Search"])


def get_global_repo() -> GlobalCatalogRepository:
    return GlobalCatalogRepository(DatabaseCore(str(settings.db_path)))


@router.get("/", response_model=list[GlobalBookResponse])
def search_global_catalog(
        query: str = Query(..., min_length=2, description="Пошуковий запит"),
        force_external: bool = Query(False, description="Примусово шукати в КСД (кнопка 'Немає в списку')"),
        limit: int | None = Query(default=None, ge=1, le=50),
        repo: GlobalCatalogRepository = Depends(get_global_repo)
):
    result_limit = limit or settings.search_max_results

    if not force_external:
        local_results = repo.search_books(query, limit=result_limit)
        if local_results:
            return local_results

    ksd_service = KsdBooksService()
    try:
        external_books = ksd_service.search_book(query, max_results=result_limit)
    except Exception as e:
        logger.error(f"Помилка зовнішнього пошуку КСД для '{query}': {e}")
        if force_external:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Зовнішній сервіс пошуку тимчасово недоступний"
            )
        return repo.search_books(query, limit=result_limit)

    cached_books = []
    for book in external_books:
        if not repo.save_to_cache(book):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Не вдалося зберегти результат пошуку в кеш"
            )

        cached_book = repo.get_from_cache_by_id(book["id"])
        if not cached_book:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Збережену книгу не вдалося отримати з кешу"
            )
        cached_books.append(cached_book)

    return cached_books