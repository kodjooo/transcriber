from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import get_settings
from app.dependencies import get_job_store, get_transcription_service
from app.main import app
from app.services.job_store import JobStore


class FakeTranscriptionService:
    def __init__(self, job_store: JobStore, result_dir: Path) -> None:
        self.job_store = job_store
        self.result_dir = result_dir
        self.should_fail = False

    def transcribe_job(self, job_id: str) -> None:
        record = self.job_store.get(job_id)
        record.status = "processing"
        self.job_store.save(record)

        if self.should_fail:
            record.status = "failed"
            record.error = "Тестовая ошибка OpenAI."
            self.job_store.save(record)
            return

        transcript_name = f"{job_id}_{Path(record.source_filename).stem}_transcript.txt"
        transcript_path = self.result_dir / transcript_name
        transcript_text = "Тестовая транскрибация для проверки API."
        transcript_path.write_text(transcript_text, encoding="utf-8")

        record.status = "completed"
        record.transcript_filename = transcript_name
        record.preview_text = transcript_text
        self.job_store.save(record)

    def get_transcript_path(self, job_id: str) -> Path:
        record = self.job_store.get(job_id)
        return self.result_dir / record.transcript_filename


@pytest.fixture()
def client(tmp_path: Path) -> TestClient:
    upload_dir = tmp_path / "uploads"
    result_dir = tmp_path / "results"
    jobs_dir = result_dir / "jobs"
    upload_dir.mkdir(parents=True, exist_ok=True)
    jobs_dir.mkdir(parents=True, exist_ok=True)

    settings = get_settings()
    job_store = JobStore(jobs_dir)
    fake_service = FakeTranscriptionService(job_store=job_store, result_dir=result_dir)

    settings.upload_dir = str(upload_dir)
    settings.result_dir = str(result_dir)

    app.dependency_overrides[get_job_store] = lambda: job_store
    app.dependency_overrides[get_transcription_service] = lambda: fake_service

    with TestClient(app) as test_client:
        test_client.fake_transcription_service = fake_service
        yield test_client

    app.dependency_overrides.clear()
