from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import Settings


def cleanup_old_files(settings: Settings) -> None:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.file_ttl_hours)

    for directory in (settings.upload_path, settings.result_path):
        _cleanup_directory(directory, cutoff)


def _cleanup_directory(directory: Path, cutoff: datetime) -> None:
    if not directory.exists():
        return

    for path in directory.rglob("*"):
        if not path.is_file():
            continue

        modified_at = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
        if modified_at < cutoff:
            path.unlink(missing_ok=True)
