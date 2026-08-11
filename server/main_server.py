from fastapi import FastAPI
from routers.books_router import router as books_router
from routers.progress_router import router as progress_router
from routers.search_router import router as search_router
from routers.shelves_router import router as shelves_router
from routers.auth_router import router as auth_router
from db.repository import DatabaseCore, DatabaseInitializer
from core.config import settings
import logging
import sys
from contextlib import asynccontextmanager

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("../app.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout)
        ]
    )
setup_logging()
logger = logging.getLogger(__name__)
logger.info("Запуск програми 'Щоденник Читача'...")

@asynccontextmanager
async def lifespan(app: FastAPI):
    core = DatabaseCore(settings.DB_NAME)
    DatabaseInitializer.init_master_db(core)
    yield
app = FastAPI(title=settings.APP_NAME, version=settings.APP_VERSION, lifespan=lifespan)


app.include_router(books_router)
app.include_router(progress_router)
app.include_router(search_router)
app.include_router(shelves_router)
app.include_router(auth_router)

@app.get("/")
def root():
    return {"message": "Сервер Book Diary успішно працює!"}