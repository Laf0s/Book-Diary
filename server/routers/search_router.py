from fastapi import APIRouter, Depends, Query
from db.repository import DatabaseCore, GlobalCatalogRepository
from services.ksd_api import KsdBooksService
from core.config import settings


router = APIRouter(prefix="/search", tags=["Global Search"])


def get_global_repo() -> GlobalCatalogRepository:
    return GlobalCatalogRepository(DatabaseCore(settings.DB_NAME))


@router.get("/", response_model=list[dict])
def search_global_catalog(
        query: str = Query(..., min_length=2, description="Пошуковий запит"),
        force_external: bool = Query(False, description="Примусово шукати в КСД (кнопка 'Немає в списку')"),
        limit: int = 10,
        repo: GlobalCatalogRepository = Depends(get_global_repo)
):
    if not force_external:
        local_results = repo.search_books(query, limit=limit)
        if local_results:
            return local_results

    ksd_service = KsdBooksService()
    external_books = ksd_service.search_book(query, max_results=limit)

    for book in external_books:
        repo.save_to_cache(book)

    return external_books