import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from server.routers.books_router import router as books_router
from server.routers.annotations_router import router as annotations_router
from server.routers.reading_logs_router import router as reading_logs_router
from server.routers.search_router import router as search_router
from server.routers.shelves_router import router as shelves_router
from server.routers.auth_router import router as auth_router
from server.routers.statistics_router import router as statistics_router
from server.db.connection import DatabaseCore
from server.db.migrations import DatabaseInitializer
from server.core.config import settings
from server.core.logging_config import setup_logging


setup_logging()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application")

    core = DatabaseCore(settings.db_path)
    DatabaseInitializer.init_master_db(core)
    app.state.db = core

    try:
        yield
    finally:
        logger.info("Application stopped")


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.include_router(auth_router)
    application.include_router(books_router)
    application.include_router(annotations_router)
    application.include_router(reading_logs_router)
    application.include_router(search_router)
    application.include_router(shelves_router)
    application.include_router(statistics_router)

    return application


app = create_app()

@app.get("/")
def root():
    return {"message": "Сервер Book Diary успішно працює!"}