import math
import subprocess
from pathlib import Path


class AudioChunkingError(Exception):
    pass


def get_audio_duration_seconds(source_path: Path) -> float:
    command = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(source_path),
    ]
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise AudioChunkingError("Не удалось определить длительность аудиофайла.")

    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise AudioChunkingError("Не удалось прочитать длительность аудиофайла.") from exc


def build_chunk_ranges(
    total_duration_seconds: float,
    chunk_seconds: int,
    overlap_seconds: int = 0,
) -> list[tuple[int, int]]:
    if total_duration_seconds <= 0:
        return [(0, chunk_seconds)]

    total_seconds = math.ceil(total_duration_seconds)
    ranges: list[tuple[int, int]] = []
    start = 0
    while start < total_seconds:
        duration = min(chunk_seconds, total_seconds - start)
        ranges.append((start, duration))
        step = max(1, chunk_seconds - max(0, overlap_seconds))
        start += step
    return ranges


def split_audio_into_chunks(
    source_path: Path,
    output_dir: Path,
    chunk_seconds: int,
    overlap_seconds: int = 0,
) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    duration_seconds = get_audio_duration_seconds(source_path)
    ranges = build_chunk_ranges(duration_seconds, chunk_seconds, overlap_seconds=overlap_seconds)
    chunk_paths: list[Path] = []

    for index, (start, duration) in enumerate(ranges, start=1):
        chunk_path = output_dir / f"{source_path.stem}_chunk_{index:03d}.mp3"
        command = [
            "ffmpeg",
            "-y",
            "-ss",
            str(start),
            "-t",
            str(duration),
            "-i",
            str(source_path),
            "-vn",
            "-acodec",
            "libmp3lame",
            "-ar",
            "16000",
            "-ac",
            "1",
            str(chunk_path),
        ]
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise AudioChunkingError("Не удалось подготовить чанки аудиофайла.")
        chunk_paths.append(chunk_path)

    return chunk_paths
