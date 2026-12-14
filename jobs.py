"""Shared in-memory video job state used by both REST and MCP tools."""
from pathlib import Path
from uuid import uuid4
import asyncio

from pydantic import BaseModel, Field

from video import render_video

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
JOBS: dict[str, dict] = {}


class VideoRequest(BaseModel):
    idea: str = Field(min_length=5, max_length=1000)
    duration_seconds: int = Field(default=30, ge=10, le=120)
    style: str = Field(default="cinematic", max_length=80)
    language: str = Field(default="Bengali", max_length=40)


def make_job(payload: VideoRequest) -> str:
    job_id = str(uuid4())
    JOBS[job_id] = {
        "id": job_id,
        "status": "queued",
        "progress": 0,
        "idea": payload.idea,
        "style": payload.style,
        "language": payload.language,
        "duration_seconds": payload.duration_seconds,
        "video_url": None,
        "error": None,
    }
    return job_id


async def process_job(job_id: str) -> None:
    job = JOBS.get(job_id)
    if job is None:
        return
    try:
        job["status"] = "processing"
        job["progress"] = 10
        output = OUTPUT_DIR / f"{job_id}.mp4"
        # Pillow/FFmpeg work is blocking; keep it off the event loop.
        await asyncio.to_thread(
            render_video,
            idea=job["idea"],
            style=job["style"],
            language=job["language"],
            duration_seconds=job["duration_seconds"],
            output_path=output,
        )
        job["progress"] = 100
        job["status"] = "completed"
        job["video_url"] = f"/outputs/{job_id}.mp4"
    except Exception as exc:  # Return a useful job failure instead of crashing the server.
        job["status"] = "failed"
        job["error"] = f"{type(exc).__name__}: {exc}"
