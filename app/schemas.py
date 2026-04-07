from typing import Literal

from pydantic import BaseModel


class UploadResponse(BaseModel):
    job_id: str
    status: Literal["uploaded"]


class StatusResponse(BaseModel):
    status: Literal["uploaded", "processing", "completed", "failed"]
    download_url: str | None = None
    preview_text: str | None = None
    error: str | None = None


class MessageResponse(BaseModel):
    detail: str
