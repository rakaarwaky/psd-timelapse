"""
Module: routers/engine_router.py

Tujuan:
    Menyediakan API render job yang canonical untuk client production.

Masalah:
    Kontrak endpoint render tersebar dan berisiko drift antara backend/frontend.

Solusi:
    Tetapkan endpoint canonical `/api/client/*` dengan compat alias endpoint lama (deprecate-first).
"""

from __future__ import annotations

import asyncio
import os
import uuid
from pathlib import Path
from typing import Any, Dict

from fastapi import (
    APIRouter,
    BackgroundTasks,
    HTTPException,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from src.core._01_taxonomy._01_value_objects._04_temporal import SequencingStrategy
from src.core._01_taxonomy._01_value_objects._10_config import (
    EngineProgress,
    ProducerConfig,
)

from ..services.connection_manager import manager

router = APIRouter(tags=["Rendering"])


class RenderRequest(BaseModel):
    psd_path: str = Field(..., min_length=1, description="Absolute path to PSD file")
    output_path: str = Field("media/output.mp4", min_length=1)
    width: int = Field(1920, gt=0, le=7680)
    height: int = Field(1080, gt=0, le=7680)
    fps: int = Field(30, gt=0, le=120)
    strategy: SequencingStrategy = SequencingStrategy.STAGGERED
    use_gpu: bool = False


class RenderResponse(BaseModel):
    status: str
    message: str
    job_id: str
    output_path: str


class ProgressResponse(BaseModel):
    status: str
    state: str
    current_frame: int
    total_frames: int
    progress_percent: float
    message: str


_active_jobs: Dict[str, Dict[str, Any]] = {}


def _default_job_state(output_path: str) -> dict[str, Any]:
    return {
        "status": "queued",
        "state": "QUEUED",
        "current_frame": 0,
        "total_frames": 0,
        "progress_percent": 0.0,
        "message": "Job queued",
        "output_path": output_path,
        "error": None,
    }


async def _run_render(
    engine, psd_path: str, config: ProducerConfig, job_id: str
) -> None:
    """Background task to run render and broadcast updates."""

    def track_progress(progress: EngineProgress) -> None:
        _active_jobs[job_id].update(
            {
                "status": "processing",
                "state": progress.state.name,
                "current_frame": progress.current_frame,
                "total_frames": progress.total_frames,
                "progress_percent": progress.progress_percent,
                "message": progress.message,
            }
        )

        # Broadcast to specific job clients
        asyncio.create_task(
            manager.broadcast_status_to_clients(
                job_id,
                {
                    "status": "processing",
                    "state": progress.state.name,
                    "progress": progress.progress_percent,
                    "message": progress.message,
                },
            )
        )

        # Broadcast to global monitor
        asyncio.create_task(
            manager.broadcast_status_to_clients(
                "global",
                {
                    "job_id": job_id,
                    "status": "processing",
                    "state": progress.state.name,
                    "progress": progress.progress_percent,
                    "message": progress.message,
                },
            )
        )

    engine.set_progress_callback(track_progress)

    try:
        _active_jobs[job_id].update(
            {
                "status": "starting",
                "state": "STARTING",
                "message": "Initializing engine",
            }
        )

        await manager.broadcast_status_to_clients(
            job_id,
            {
                "status": "starting",
                "progress": 0,
                "message": "Initializing Engine...",
            },
        )

        await manager.broadcast_status_to_clients(
            "global",
            {
                "job_id": job_id,
                "status": "starting",
                "progress": 0,
                "message": "Initializing Engine...",
            },
        )

        engine.load_psd(psd_path)
        engine.generate_timeline(config.strategy)
        engine.render(config)

        _active_jobs[job_id].update(
            {
                "status": "completed",
                "state": "COMPLETE",
                "progress_percent": 100.0,
                "message": "Render completed",
            }
        )

        await manager.broadcast_status_to_clients(
            job_id,
            {
                "status": "completed",
                "progress": 100,
                "message": "Render Complete!",
            },
        )

        await manager.broadcast_status_to_clients(
            "global",
            {
                "job_id": job_id,
                "status": "completed",
                "progress": 100,
                "message": "Render Complete!",
            },
        )
    except Exception as exc:  # pragma: no cover - runtime failure path
        _active_jobs[job_id].update(
            {
                "status": "failed",
                "state": "FAILED",
                "message": str(exc),
                "error": str(exc),
            }
        )

        await manager.broadcast_status_to_clients(
            job_id,
            {"status": "error", "progress": 0, "message": str(exc)},
        )

        await manager.broadcast_status_to_clients(
            "global",
            {"job_id": job_id, "status": "error", "progress": 0, "message": str(exc)},
        )


@router.post("/client/render", response_model=RenderResponse)
async def create_job(
    request: RenderRequest,
    background_tasks: BackgroundTasks,
    fastapi_req: Request,
) -> RenderResponse:
    """Canonical endpoint: Start a new render job."""
    if not os.path.exists(request.psd_path):
        raise HTTPException(
            status_code=404,
            detail=f"PSD not found: {request.psd_path}",
        )

    engine = getattr(fastapi_req.app.state, "engine", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="Render engine not initialized")

    config = ProducerConfig(
        output_path=request.output_path,
        fps=request.fps,
        width=request.width,
        height=request.height,
        strategy=request.strategy,
        use_gpu=request.use_gpu,
    )

    job_id = str(uuid.uuid4())[:8]
    _active_jobs[job_id] = _default_job_state(request.output_path)

    background_tasks.add_task(_run_render, engine, request.psd_path, config, job_id)

    return RenderResponse(
        status="started",
        message=f"Job {job_id} initiated",
        job_id=job_id,
        output_path=request.output_path,
    )


@router.post("/render/jobs", response_model=RenderResponse, include_in_schema=False)
async def create_job_legacy(
    request: RenderRequest,
    background_tasks: BackgroundTasks,
    fastapi_req: Request,
) -> RenderResponse:
    """Legacy compatibility alias (deprecated-first)."""
    return await create_job(request, background_tasks, fastapi_req)


@router.get("/client/progress/{job_id}", response_model=ProgressResponse)
async def get_job_progress(job_id: str) -> ProgressResponse:
    """Canonical endpoint: Get job progress."""
    if job_id not in _active_jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    p = _active_jobs[job_id]
    return ProgressResponse(
        status=str(p.get("status", "unknown")),
        state=str(p.get("state", "UNKNOWN")),
        current_frame=int(p.get("current_frame", 0)),
        total_frames=int(p.get("total_frames", 0)),
        progress_percent=float(p.get("progress_percent", 0.0)),
        message=str(p.get("message", "")),
    )


@router.get(
    "/render/jobs/{job_id}/progress",
    response_model=ProgressResponse,
    include_in_schema=False,
)
async def get_job_progress_legacy(job_id: str) -> ProgressResponse:
    """Legacy compatibility alias (deprecated-first)."""
    return await get_job_progress(job_id)


@router.get("/client/download/{job_id}")
async def download_job_output(job_id: str) -> FileResponse:
    """Canonical endpoint: Download completed render output."""
    job = _active_jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.get("status") != "completed":
        raise HTTPException(
            status_code=409,
            detail=f"Job not completed yet (status={job.get('status')})",
        )

    output_path = Path(str(job.get("output_path", "")))
    if (not output_path.exists()) or (not output_path.is_file()):
        raise HTTPException(status_code=404, detail="Output file not found")

    return FileResponse(output_path, media_type="video/mp4", filename=output_path.name)


@router.get("/render/jobs/{job_id}/download", include_in_schema=False)
async def download_job_output_legacy(job_id: str) -> FileResponse:
    """Legacy compatibility alias (deprecated-first)."""
    return await download_job_output(job_id)


@router.websocket("/client/ws/status/{job_id}")
async def websocket_status(websocket: WebSocket, job_id: str) -> None:
    """Canonical WebSocket route for real-time status updates."""
    await manager.connect_client(websocket, job_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect_client(websocket, job_id)


@router.websocket("/render/ws/status/{job_id}")
async def websocket_status_legacy(websocket: WebSocket, job_id: str) -> None:
    """Legacy compatibility alias (deprecated-first)."""
    await websocket_status(websocket, job_id)
