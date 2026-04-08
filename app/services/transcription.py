import logging
import shutil
from pathlib import Path

import httpx
from openai import OpenAI
from openai import BadRequestError, RateLimitError

from app.config import Settings
from app.services.audio_chunker import AudioChunkingError, split_audio_into_chunks
from app.services.file_manager import build_preview, build_transcript_filename
from app.services.job_store import JobNotFoundError, JobStore


logger = logging.getLogger(__name__)


class TranscriptionService:
    def __init__(self, settings: Settings, job_store: JobStore) -> None:
        self.settings = settings
        self.job_store = job_store
        self.client = self._build_openai_client()

    def transcribe_job(self, job_id: str) -> None:
        record = self.job_store.get(job_id)
        if record.status == "completed":
            return

        record.status = "processing"
        record.error = None
        self.job_store.save(record)

        source_path = self.settings.upload_path / record.stored_filename
        transcript_filename = build_transcript_filename(record.source_filename)
        transcript_path = self.settings.result_path / f"{job_id}_{transcript_filename}"
        chunk_dir = self.settings.result_path / "chunks" / job_id

        try:
            logger.info("Запуск транскрибации для задачи %s", job_id)
            chunk_paths = split_audio_into_chunks(
                source_path=source_path,
                output_dir=chunk_dir,
                chunk_seconds=self.settings.transcription_chunk_seconds,
            )
            transcript_parts: list[str] = []

            for chunk_path in chunk_paths:
                with chunk_path.open("rb") as audio_file:
                    transcription = self.client.audio.transcriptions.create(
                        model=self.settings.whisper_model,
                        file=audio_file,
                        response_format="text",
                    )
                transcript_parts.append(str(transcription).strip())

            transcript_text = "\n\n".join(part for part in transcript_parts if part)
            transcript_path.write_text(transcript_text, encoding="utf-8")

            record.status = "completed"
            record.transcript_filename = transcript_path.name
            record.preview_text = build_preview(transcript_text)
            self.job_store.save(record)
            logger.info("Транскрибация завершена для задачи %s", job_id)
        except RateLimitError:
            logger.exception("Недостаточно квоты OpenAI для задачи %s", job_id)
            record.status = "failed"
            record.error = "Недостаточно квоты OpenAI. Проверьте billing и лимиты аккаунта."
            self.job_store.save(record)
        except BadRequestError as exc:
            logger.exception("Некорректный запрос транскрибации для задачи %s", job_id)
            record.status = "failed"
            record.error = str(exc)
            self.job_store.save(record)
        except AudioChunkingError:
            logger.exception("Ошибка подготовки чанков для задачи %s", job_id)
            record.status = "failed"
            record.error = "Не удалось подготовить аудиофайл к транскрибации."
            self.job_store.save(record)
        except Exception:
            logger.exception("Ошибка транскрибации для задачи %s", job_id)
            record.status = "failed"
            record.error = "Не удалось выполнить транскрибацию. Проверьте файл и настройки OpenAI."
            self.job_store.save(record)
        finally:
            self._cleanup_chunk_dir(chunk_dir)

    def get_transcript_path(self, job_id: str):
        record = self.job_store.get(job_id)
        if record.status != "completed" or not record.transcript_filename:
            raise JobNotFoundError(job_id)
        return self.settings.result_path / record.transcript_filename

    def _cleanup_chunk_dir(self, chunk_dir: Path) -> None:
        if chunk_dir.exists():
            shutil.rmtree(chunk_dir, ignore_errors=True)

    def _build_openai_client(self) -> OpenAI:
        if not self.settings.openai_proxy_url:
            return OpenAI(api_key=self.settings.openai_api_key)

        proxy_url = self._build_proxy_url()
        transport = httpx.HTTPTransport(proxy=proxy_url)
        http_client = httpx.Client(transport=transport, timeout=300.0)
        logger.info("Клиент OpenAI настроен для работы через прокси")
        return OpenAI(
            api_key=self.settings.openai_api_key,
            http_client=http_client,
        )

    def _build_proxy_url(self) -> str:
        proxy_url = self.settings.openai_proxy_url
        if not proxy_url:
            raise ValueError("Прокси URL не задан.")

        username = self.settings.openai_proxy_username
        password = self.settings.openai_proxy_password
        if not username:
            return proxy_url

        scheme, separator, rest = proxy_url.partition("://")
        if not separator:
            return proxy_url

        credentials = username
        if password:
            credentials = f"{credentials}:{password}"

        return f"{scheme}://{credentials}@{rest}"
