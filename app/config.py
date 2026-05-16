from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    openai_api_key: str = Field(alias="OPENAI_API_KEY")
    openai_proxy_url: str | None = Field(default=None, alias="OPENAI_PROXY_URL")
    openai_proxy_username: str | None = Field(default=None, alias="OPENAI_PROXY_USERNAME")
    openai_proxy_password: str | None = Field(default=None, alias="OPENAI_PROXY_PASSWORD")
    max_file_size_mb: int = Field(default=25, alias="MAX_FILE_SIZE_MB")
    upload_dir: str = Field(default="uploads", alias="UPLOAD_DIR")
    result_dir: str = Field(default="results", alias="RESULT_DIR")
    whisper_model: str = Field(default="gpt-4o-transcribe", alias="WHISPER_MODEL")
    file_ttl_hours: int = Field(default=24, alias="FILE_TTL_HOURS")
    transcription_chunk_minutes: int = Field(default=20, alias="TRANSCRIPTION_CHUNK_MINUTES")
    transcription_chunk_overlap_seconds: int = Field(default=10, alias="TRANSCRIPTION_CHUNK_OVERLAP_SECONDS")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def upload_path(self) -> Path:
        return (BASE_DIR / self.upload_dir).resolve()

    @property
    def result_path(self) -> Path:
        return (BASE_DIR / self.result_dir).resolve()

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def transcription_chunk_seconds(self) -> int:
        return self.transcription_chunk_minutes * 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
