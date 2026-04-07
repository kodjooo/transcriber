import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.logging_config import setup_logging
from app.routes.api import router as api_router
from app.routes.health import router as health_router
from app.routes.pages import router as pages_router
from app.services.cleanup import cleanup_old_files
from app.services.storage import ensure_storage_dirs


@asynccontextmanager
async def lifespan(_: FastAPI):
    setup_logging()
    settings = get_settings()
    ensure_storage_dirs(settings)
    cleanup_old_files(settings)
    logging.getLogger(__name__).info("Приложение запущено")
    yield


app = FastAPI(title="Transcriber", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.include_router(pages_router)
app.include_router(health_router)
app.include_router(api_router)
