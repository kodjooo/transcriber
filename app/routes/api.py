from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.config import Settings, get_settings
from app.dependencies import get_job_store, get_transcription_service
from app.schemas import MessageResponse, StatusResponse, UploadResponse
from app.services.file_manager import FileValidationError, save_uploaded_file
from app.services.job_store import JobNotFoundError, JobStore
from app.services.transcription import TranscriptionService


router = APIRouter(tags=["transcription"])


@router.post(
    "/upload",
    response_model=UploadResponse,
    responses={400: {"model": MessageResponse}},
)
async def upload_file(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
    job_store: JobStore = Depends(get_job_store),
) -> UploadResponse:
    try:
        record = await save_uploaded_file(file, settings, job_store)
        return UploadResponse(job_id=record.job_id, status="uploaded")
    except FileValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post(
    "/transcribe/{job_id}",
    response_model=MessageResponse,
    responses={404: {"model": MessageResponse}},
)
async def transcribe_file(
    job_id: str,
    background_tasks: BackgroundTasks,
    job_store: JobStore = Depends(get_job_store),
    transcription_service: TranscriptionService = Depends(get_transcription_service),
) -> MessageResponse:
    try:
        record = job_store.get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена.") from exc

    if record.status == "processing":
        return MessageResponse(detail="Транскрибация уже выполняется.")

    if record.status == "completed":
        return MessageResponse(detail="Транскрибация уже завершена.")

    background_tasks.add_task(transcription_service.transcribe_job, job_id)
    return MessageResponse(detail="Транскрибация запущена.")


@router.get(
    "/status/{job_id}",
    response_model=StatusResponse,
    responses={404: {"model": MessageResponse}},
)
async def get_status(job_id: str, job_store: JobStore = Depends(get_job_store)) -> StatusResponse:
    try:
        record = job_store.get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена.") from exc

    download_url = f"/download/{job_id}" if record.status == "completed" else None
    return StatusResponse(
        status=record.status,
        download_url=download_url,
        preview_text=record.preview_text,
        error=record.error,
    )


@router.get("/download/{job_id}", responses={404: {"model": MessageResponse}})
async def download_transcript(
    job_id: str,
    job_store: JobStore = Depends(get_job_store),
    transcription_service: TranscriptionService = Depends(get_transcription_service),
) -> FileResponse:
    try:
        record = job_store.get(job_id)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Задача не найдена.") from exc

    if record.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Результат еще не готов для скачивания.",
        )

    path = transcription_service.get_transcript_path(job_id)
    return FileResponse(path=path, media_type="text/plain; charset=utf-8", filename=path.name)
