from pathlib import Path

from app.config import Settings


def ensure_storage_dirs(settings: Settings) -> None:
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    settings.result_path.mkdir(parents=True, exist_ok=True)


def resolve_job_file(directory: Path, filename: str) -> Path:
    return directory / filename
