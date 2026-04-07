import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal


JobStatus = Literal["uploaded", "processing", "completed", "failed"]


@dataclass
class JobRecord:
    job_id: str
    status: JobStatus
    source_filename: str
    stored_filename: str
    transcript_filename: str | None = None
    preview_text: str | None = None
    error: str | None = None


class JobNotFoundError(Exception):
    pass


class JobStore:
    def __init__(self, storage_dir: Path) -> None:
        self.storage_dir = storage_dir
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def _job_path(self, job_id: str) -> Path:
        return self.storage_dir / f"{job_id}.json"

    def create(self, record: JobRecord) -> JobRecord:
        self.save(record)
        return record

    def save(self, record: JobRecord) -> None:
        self._job_path(record.job_id).write_text(
            json.dumps(asdict(record), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def get(self, job_id: str) -> JobRecord:
        path = self._job_path(job_id)
        if not path.exists():
            raise JobNotFoundError(job_id)
        data = json.loads(path.read_text(encoding="utf-8"))
        return JobRecord(**data)
