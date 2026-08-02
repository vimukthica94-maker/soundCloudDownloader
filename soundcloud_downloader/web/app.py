"""
FastAPI Server for SoundCloud Audio Downloader Web Application.
"""

import os
import uuid
import asyncio
import logging
from typing import Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from soundcloud_downloader.core.downloader import SoundCloudDownloader, SUPPORTED_FORMATS, DEFAULT_OUTPUT_DIR
from soundcloud_downloader.core.utils import validate_soundcloud_url

logger = logging.getLogger("uvicorn")

app = FastAPI(
    title="SoundCloud Audio Downloader API",
    description="API for inspecting metadata and downloading audio from SoundCloud",
    version="1.0.0"
)

# Enable CORS for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Shared downloader instance and job store
downloader = SoundCloudDownloader()
executor = ThreadPoolExecutor(max_workers=4)

# In-memory download jobs repository
# job_id -> { status, percentage, filename, result, error }
download_jobs: Dict[str, Dict[str, Any]] = {}


class InfoRequest(BaseModel):
    url: str

class DownloadRequest(BaseModel):
    url: str
    format: Optional[str] = "mp3"
    quality: Optional[str] = "320"


def _process_download_job(job_id: str, url: str, audio_format: str, audio_quality: str):
    """Background task executing download in thread pool."""
    def progress_callback(p_data: dict):
        if job_id in download_jobs:
            download_jobs[job_id]["percentage"] = p_data.get("percentage", 0)
            download_jobs[job_id]["speed"] = p_data.get("speed", 0)
            download_jobs[job_id]["eta"] = p_data.get("eta", 0)
            download_jobs[job_id]["current_file"] = p_data.get("filename", "")
            if p_data.get("status") == "finished":
                download_jobs[job_id]["status"] = "processing_metadata"

    try:
        download_jobs[job_id]["status"] = "downloading"
        res = downloader.download(
            url=url,
            audio_format=audio_format,
            audio_quality=audio_quality,
            progress_callback=progress_callback
        )
        download_jobs[job_id]["status"] = "completed"
        download_jobs[job_id]["percentage"] = 100
        download_jobs[job_id]["result"] = res
    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        download_jobs[job_id]["status"] = "failed"
        download_jobs[job_id]["error"] = str(e)


@app.post("/api/info")
async def get_track_info(req: InfoRequest):
    """Fetch track or playlist info without downloading."""
    if not validate_soundcloud_url(req.url):
        raise HTTPException(status_code=400, detail="Invalid SoundCloud URL.")

    loop = asyncio.get_running_loop()
    try:
        info = await loop.run_in_executor(executor, downloader.fetch_info, req.url)
        return JSONResponse(content={"success": True, "info": info})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/download")
async def start_download(req: DownloadRequest, background_tasks: BackgroundTasks):
    """Start asynchronous download job."""
    if not validate_soundcloud_url(req.url):
        raise HTTPException(status_code=400, detail="Invalid SoundCloud URL.")
    
    fmt = (req.format or "mp3").lower()
    if fmt not in SUPPORTED_FORMATS:
        raise HTTPException(status_code=400, detail=f"Unsupported format. Choose from {SUPPORTED_FORMATS}")

    job_id = str(uuid.uuid4())
    download_jobs[job_id] = {
        "job_id": job_id,
        "url": req.url,
        "format": fmt,
        "quality": req.quality or "320",
        "status": "queued",
        "percentage": 0,
        "speed": 0,
        "eta": 0,
        "current_file": "",
        "result": None,
        "error": None
    }

    background_tasks.add_task(_process_download_job, job_id, req.url, fmt, req.quality or "320")

    return JSONResponse(content={"success": True, "job_id": job_id})


@app.get("/api/status/{job_id}")
async def get_job_status(job_id: str):
    """Poll status of an active download job."""
    if job_id not in download_jobs:
        raise HTTPException(status_code=404, detail="Job ID not found.")
    return JSONResponse(content=download_jobs[job_id])


@app.get("/api/file/{filename}")
async def serve_audio_file(filename: str):
    """Serve downloaded audio file for browser playback or download."""
    target_path = os.path.join(DEFAULT_OUTPUT_DIR, filename)
    if not os.path.exists(target_path):
        raise HTTPException(status_code=404, detail="File not found on server.")
    return FileResponse(target_path, media_type="audio/mpeg", filename=filename)


# Mount static assets for web UI
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def serve_index():
    """Serve main single-page web app."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return JSONResponse(content={"message": "SoundCloud Downloader Web API running."})
