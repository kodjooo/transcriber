from functools import lru_cache

from app.config import get_settings
from app.services.job_store import JobStore
from app.services.transcription import TranscriptionService


@lru_cache
def get_job_store() -> JobStore:
    settings = get_settings()
    return JobStore(settings.result_path / "jobs")


@lru_cache
def get_transcription_service() -> TranscriptionService:
    return TranscriptionService(get_settings(), get_job_store())
