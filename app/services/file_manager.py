import re
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.config import Settings
from app.services.job_store import JobRecord, JobStore


ALLOWED_EXTENSIONS = {"mp3", "mp4", "mpeg", "mpga", "m4a", "wav", "webm"}
ALLOWED_CONTENT_TYPES = {
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "video/mp4",
    "audio/x-m4a",
    "audio/m4a",
    "audio/wav",
    "audio/x-wav",
    "audio/webm",
    "video/webm",
}
PREVIEW_LENGTH = 300


class FileValidationError(Exception):
    pass


def sanitize_filename(filename: str) -> str:
    cleaned = re.sub(r"[^A-Za-zА-Яа-я0-9._-]+", "_", filename).strip("._")
    return cleaned or "audio"


async def save_uploaded_file(
    upload_file: UploadFile,
    settings: Settings,
    job_store: JobStore,
) -> JobRecord:
    if not upload_file.filename:
        raise FileValidationError("Файл не выбран.")

    safe_name = sanitize_filename(upload_file.filename)
    extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
    if extension not in ALLOWED_EXTENSIONS:
        raise FileValidationError("Неподдерживаемый формат файла.")

    if upload_file.content_type and upload_file.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise FileValidationError("Неподдерживаемый MIME-тип файла.")

    content = await upload_file.read(settings.max_file_size_bytes + 1)
    if len(content) > settings.max_file_size_bytes:
        raise FileValidationError(
            f"Размер файла превышает {settings.max_file_size_mb} МБ."
        )

    job_id = str(uuid.uuid4())
    stored_filename = f"{job_id}_{safe_name}"
    target_path = settings.upload_path / stored_filename
    target_path.write_bytes(content)

    record = JobRecord(
        job_id=job_id,
        status="uploaded",
        source_filename=safe_name,
        stored_filename=stored_filename,
    )
    return job_store.create(record)


def build_transcript_filename(source_filename: str) -> str:
    source_path = Path(source_filename)
    return f"{source_path.stem}_transcript.txt"


def build_preview(text: str) -> str:
    normalized = text.strip()
    if len(normalized) <= PREVIEW_LENGTH:
        return normalized
    return f"{normalized[:PREVIEW_LENGTH].rstrip()}..."
