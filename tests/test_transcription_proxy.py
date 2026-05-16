from app.config import Settings
from app.services.job_store import JobStore
from app.services.transcription import TranscriptionService


def build_settings() -> Settings:
    settings = Settings(
        OPENAI_API_KEY="test-key",
        MAX_FILE_SIZE_MB=25,
        UPLOAD_DIR="uploads",
        RESULT_DIR="results",
        WHISPER_MODEL="gpt-4o-transcribe",
        FILE_TTL_HOURS=24,
        TRANSCRIPTION_CHUNK_MINUTES=20,
        TRANSCRIPTION_CHUNK_OVERLAP_SECONDS=10,
    )
    settings.openai_proxy_url = None
    settings.openai_proxy_username = None
    settings.openai_proxy_password = None
    return settings


def test_build_proxy_url_without_credentials(tmp_path):
    settings = build_settings()
    settings.openai_proxy_url = "http://proxy.example.com:8080"
    settings.openai_proxy_username = None
    settings.openai_proxy_password = None
    job_store = JobStore(tmp_path / "jobs")
    service = TranscriptionService(settings=settings, job_store=job_store)

    assert service._build_proxy_url() == "http://proxy.example.com:8080"


def test_build_proxy_url_with_credentials(tmp_path):
    settings = build_settings()
    settings.openai_proxy_url = "http://proxy.example.com:8080"
    settings.openai_proxy_username = "user"
    settings.openai_proxy_password = "pass"
    job_store = JobStore(tmp_path / "jobs")
    service = TranscriptionService(settings=settings, job_store=job_store)

    assert service._build_proxy_url() == "http://user:pass@proxy.example.com:8080"


def test_merge_transcript_parts_removes_overlap(tmp_path):
    settings = build_settings()
    job_store = JobStore(tmp_path / "jobs")
    service = TranscriptionService(settings=settings, job_store=job_store)

    merged = service._merge_transcript_parts(
        [
            "Мы начинаем важный разговор о проекте",
            "важный разговор о проекте и согласуем сроки",
        ]
    )

    assert merged == "Мы начинаем важный разговор о проекте и согласуем сроки"
