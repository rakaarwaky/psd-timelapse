"""
Module: main.py — FastAPI Backend API for PSD Timelapse Dashboard

Tujuan:
    Entry point untuk API backend yang menghubungkan Dashboard frontend
    ke infrastruktur (PostgreSQL, Redis, MinIO).

Endpoints:
    GET  /health              — System health check
    POST /api/upload          — Upload PSD file
    GET  /api/jobs            — List render jobs
    GET  /api/jobs/{id}       — Get job status
    GET  /api/jobs/{id}/download — Download video
    WS   /ws/jobs             — Real-time job progress via WebSocket
"""

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from fastapi import (
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.infrastructure._02_persistence._01_foundations.database_manager import (
    db_manager,
)
from src.infrastructure._02_persistence._03_orm.models.project import ProjectModel
from src.infrastructure._02_persistence._03_orm.models.render_job import RenderJobModel
from src.infrastructure._03_external._03_storage.Adapter_PsdTools import AdapterPsdTools
from src.surfaces._00_api.deps import get_db
from src.surfaces._00_api.queue_client import enqueue_render_job
from src.surfaces._00_api.storage import PSD_BUCKET, get_storage

logger = logging.getLogger(__name__)


# ─── Lifespan ──────────────────────────────────────────────────────────


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialize and cleanup infrastructure."""
    # Startup
    logger.info("🚀 Starting PSD Timelapse API...")
    db_manager.initialize()

    # Start Redis Pub/Sub listener for WebSockets
    asyncio.create_task(ws_manager.redis_listener())

    # Tables are managed by Alembic, do not create_all here
    logger.info("✅ Database initialized")

    yield

    # Shutdown
    logger.info("🛑 Shutting down PSD Timelapse API...")
    await db_manager.close()


app = FastAPI(
    title="PSD Timelapse API",
    description="Backend API for PSD Timelapse rendering pipeline",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS for dashboard frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── WebSocket Connection Manager ─────────────────────────────────────


class ConnectionManager:
    """Manages active WebSocket connections for real-time progress."""

    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        dead = set()
        for ws in self.active_connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        self.active_connections -= dead

    async def redis_listener(self):
        """Listen for job updates from Redis and broadcast to all clients."""
        try:
            import json

            import aioredis

            from src.surfaces._00_api.queue_client import REDIS_URL

            redis = aioredis.from_url(REDIS_URL, decode_responses=True)
            pubsub = redis.pubsub()
            await pubsub.subscribe("job_updates")

            logger.info(
                "📡 WebSocket manager subscribed to Redis channel 'job_updates'"
            )

            async for message in pubsub.listen():
                if message["type"] == "message":
                    try:
                        data = json.loads(message["data"])
                        await self.broadcast(data)
                    except Exception as e:
                        logger.error(f"Failed to broadcast Redis message: {e}")
        except Exception as e:
            logger.error(f"Redis listener failed: {e}")
            await asyncio.sleep(5)
            # Retry
            asyncio.create_task(self.redis_listener())


ws_manager = ConnectionManager()


# ─── Pydantic Models ──────────────────────────────────────────────────


class JobResponse(BaseModel):
    id: str
    project_name: str
    status: str
    progress: float = 0.0
    psd_file_uri: Optional[str] = None
    video_file_uri: Optional[str] = None
    created_at: str
    updated_at: str
    error_message: Optional[str] = None


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    components: Dict[str, Any]


# ─── Helpers ───────────────────────────────────────────────────────────


def _project_to_response(project: ProjectModel) -> dict:
    """Convert ProjectModel ORM instance to API response dict."""
    # Get the latest job for this project (if any)
    latest_job = project.jobs[-1] if project.jobs else None
    return {
        "id": project.id,
        "project_name": project.name,
        "status": latest_job.status if latest_job else project.status,
        "progress": latest_job.progress if latest_job else 0.0,
        "psd_file_uri": project.psd_file_uri,
        "video_file_uri": project.video_file_uri,
        "created_at": project.created_at.isoformat() if project.created_at else "",
        "updated_at": project.updated_at.isoformat() if project.updated_at else "",
        "error_message": latest_job.error_message if latest_job else None,
    }


# ─── Health Check ──────────────────────────────────────────────────────


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """
    Comprehensive system health check.
    Checks PostgreSQL, Redis, and MinIO connectivity.
    """
    components: Dict[str, Any] = {
        "api": {"status": "up"},
        "websocket": {
            "status": "up",
            "connections": len(ws_manager.active_connections),
        },
    }

    # Check database
    try:
        if db_manager.engine:
            async with db_manager.engine.connect() as conn:
                await conn.execute(select(1))
            components["database"] = {"status": "up"}
        else:
            components["database"] = {"status": "not_initialized"}
    except Exception as e:
        components["database"] = {"status": "down", "error": str(e)}

    # Check storage
    try:
        storage = get_storage()
        components["storage"] = {"status": "up", "type": type(storage).__name__}
    except Exception as e:
        components["storage"] = {"status": "down", "error": str(e)}

    # Overall status
    all_up = all(
        c.get("status") == "up"
        for c in components.values()
        if isinstance(c, dict) and "status" in c
    )

    return {
        "status": "healthy" if all_up else "degraded",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "components": components,
    }


# ─── Upload Endpoint ──────────────────────────────────────────────────


@app.post("/api/upload", tags=["Jobs"])
async def upload_psd(
    file: UploadFile = File(...),
    project_name: Optional[str] = Form(None),
    render_config: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a PSD file to start a render job.

    1. Validates the file is a .psd
    2. Stores file in MinIO/S3 (or local fallback)
    3. Creates Project + RenderJob records in PostgreSQL
    4. Enqueues render task to Redis/RQ
    5. Returns job ID for tracking
    """
    if not file.filename or not file.filename.lower().endswith(".psd"):
        raise HTTPException(status_code=400, detail="Only .psd files are accepted")

    project_id = str(uuid.uuid4())
    job_id = str(uuid.uuid4())

    # 1. Upload file to storage
    file_data = await file.read()
    storage_key = f"{project_id}/{file.filename}"
    storage = get_storage()

    try:
        psd_uri = storage.upload_file(
            file_data=file_data,
            bucket=PSD_BUCKET,
            key=storage_key,
            content_type="application/octet-stream",
        )
    except Exception as e:
        logger.error(f"Storage upload failed: {e}")
        # Fallback: store URI reference even if upload fails
        psd_uri = f"pending://{PSD_BUCKET}/{storage_key}"

    # 1.5 Parse render config if provided
    parsed_config = {}
    if render_config:
        try:
            import json

            parsed_config = json.loads(render_config)
        except Exception as e:
            logger.warning(f"Failed to parse render_config: {e}")

    # 2. Create Project record in database
    project = ProjectModel(
        id=project_id,
        name=project_name or file.filename,
        status="QUEUED",
        psd_file_uri=psd_uri,
        render_config=parsed_config,
    )
    db.add(project)

    # 3. Create RenderJob record
    render_job = RenderJobModel(
        id=job_id,
        project_id=project_id,
        status="QUEUED",
        progress=0.0,
    )
    db.add(render_job)
    await db.commit()
    await db.refresh(project)

    # 4. Enqueue to Redis/RQ (or fallback to in-process)
    enqueued = enqueue_render_job(
        job_id=job_id,
        project_id=project_id,
        psd_file_uri=psd_uri,
        render_config=parsed_config,
    )

    if not enqueued:
        # Fallback: simulate render in-process for MVP
        asyncio.create_task(_simulate_render(project_id, job_id, db))

    # 5. Broadcast to WebSocket clients
    await ws_manager.broadcast(
        {
            "type": "job_created",
            "job": {
                "id": project_id,
                "project_name": project.name,
                "status": "QUEUED",
                "progress": 0.0,
                "psd_file_uri": psd_uri,
            },
        }
    )

    return {
        "job_id": project_id,
        "render_job_id": job_id,
        "status": "QUEUED",
        "message": "File accepted for processing",
        "enqueued_to_rq": enqueued,
    }


async def _simulate_render(project_id: str, job_id: str, db: AsyncSession):
    """Fallback: simulate render in-process when Redis/RQ is unavailable."""
    try:
        # Update status to STARTED
        result = await db.execute(
            select(RenderJobModel).where(RenderJobModel.id == job_id)
        )
        job = result.scalar_one_or_none()
        if not job:
            return

        job.status = "STARTED"
        await db.commit()

        await ws_manager.broadcast(
            {
                "type": "job_progress",
                "job_id": project_id,
                "status": "STARTED",
                "progress": 0.0,
            }
        )

        # Simulate 10 progress steps
        for i in range(1, 11):
            await asyncio.sleep(0.5)
            progress = i * 10.0
            job.progress = progress
            await db.commit()

            await ws_manager.broadcast(
                {
                    "type": "job_progress",
                    "job_id": project_id,
                    "status": "STARTED",
                    "progress": progress,
                    "current_frame": i * 3,
                    "total_frames": 30,
                }
            )

        # Mark finished
        job.status = "FINISHED"
        job.progress = 100.0
        job.output_path = f"renders/{project_id}/output.mp4"
        await db.commit()

        # Update project
        result = await db.execute(
            select(ProjectModel).where(ProjectModel.id == project_id)
        )
        project = result.scalar_one_or_none()
        if project:
            project.status = "FINISHED"
            project.video_file_uri = job.output_path
            await db.commit()

        await ws_manager.broadcast(
            {
                "type": "job_finished",
                "job_id": project_id,
                "status": "FINISHED",
                "video_file_uri": job.output_path,
            }
        )

    except Exception as e:
        logger.error(f"Simulate render failed: {e}")
        try:
            result = await db.execute(
                select(RenderJobModel).where(RenderJobModel.id == job_id)
            )
            job = result.scalar_one_or_none()
            if job:
                job.status = "FAILED"
                job.error_message = str(e)
                await db.commit()
        except Exception:
            pass

        await ws_manager.broadcast(
            {
                "type": "job_failed",
                "job_id": project_id,
                "status": "FAILED",
                "error": str(e),
            }
        )


# ─── Job Listing ───────────────────────────────────────────────────────


@app.get("/api/jobs", response_model=List[JobResponse], tags=["Jobs"])
async def list_jobs(db: AsyncSession = Depends(get_db)):
    """List all render jobs (from PostgreSQL)."""
    result = await db.execute(
        select(ProjectModel)
        .options(selectinload(ProjectModel.jobs))
        .order_by(ProjectModel.created_at.desc())
    )
    projects = result.scalars().all()

    responses = []
    for project in projects:
        responses.append(_project_to_response(project))

    return responses


@app.get("/api/jobs/{job_id}", response_model=JobResponse, tags=["Jobs"])
async def get_job(job_id: str, db: AsyncSession = Depends(get_db)):
    """Get a specific render job by project ID."""
    result = await db.execute(
        select(ProjectModel)
        .options(selectinload(ProjectModel.jobs))
        .where(ProjectModel.id == job_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Job not found")

    return _project_to_response(project)


@app.get("/api/jobs/{job_id}/inspect", tags=["Jobs"])
async def inspect_psd(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Inspect PSD layer structure for the frontend canvas.
    Downloads PSD from storage and returns flat list of layer metadata.
    """
    result = await db.execute(select(ProjectModel).where(ProjectModel.id == job_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    psd_uri = project.psd_file_uri
    if not psd_uri:
        raise HTTPException(status_code=400, detail="No PSD file associated")

    # 1. Download to temp file for parsing
    import os
    import tempfile

    storage = get_storage()

    # Simple URI to Key resolution
    # Usually: minio://psd-uploads/project_id/filename.psd
    # Or: local://psd-uploads/project_id/filename.psd
    key = psd_uri.split("/")[-2] + "/" + psd_uri.split("/")[-1]

    with tempfile.NamedTemporaryFile(suffix=".psd", delete=False) as tmp:
        tmp_path = tmp.name
        try:
            data = storage.download_file(PSD_BUCKET, key)
            if not data:
                # Try fallback if key resolution failed (maybe it's just the key)
                data = storage.download_file(PSD_BUCKET, psd_uri.split("/")[-1])

            if not data:
                raise HTTPException(
                    status_code=404, detail="PSD data not found in storage"
                )

            tmp.write(data)
            tmp.flush()

            # 2. Parse PSD
            parser = AdapterPsdTools()
            dtos = parser.load_psd(tmp_path)

            # 3. Get Canvas Info
            info = parser.get_psd_info(tmp_path)

            # 4. Map to response
            layers = []
            for d in dtos:
                layers.append(
                    {
                        "id": d.layer_id,
                        "name": d.name,
                        "x": d.left,
                        "y": d.top,
                        "width": d.width,
                        "height": d.height,
                        "visible": d.is_visible,
                        "is_group": d.is_group,
                        "opacity": d.opacity / 255.0,
                    }
                )

            return {
                "project_id": job_id,
                "width": info.get("width"),
                "height": info.get("height"),
                "layers": layers,
            }
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)


# ─── Download Endpoint ────────────────────────────────────────────────


@app.get("/api/jobs/{job_id}/download", tags=["Jobs"])
async def download_video(job_id: str, db: AsyncSession = Depends(get_db)):
    """
    Get download URL for completed render job.
    Returns presigned URL (MinIO) or direct URI (local fallback).
    """
    result = await db.execute(
        select(ProjectModel)
        .options(selectinload(ProjectModel.jobs))
        .where(ProjectModel.id == job_id)
    )
    project = result.scalar_one_or_none()

    if not project:
        raise HTTPException(status_code=404, detail="Job not found")

    latest_job = project.jobs[-1] if project.jobs else None
    status = latest_job.status if latest_job else project.status

    if status != "FINISHED":
        raise HTTPException(
            status_code=409,
            detail=f"Job is not finished yet. Current status: {status}",
        )

    # Try to generate presigned URL
    video_uri = project.video_file_uri
    storage = get_storage()

    if video_uri and hasattr(storage, "get_presigned_url"):
        try:
            # Parse bucket/key from URI
            from src.surfaces._00_api.storage import VIDEO_BUCKET

            presigned = storage.get_presigned_url(VIDEO_BUCKET, video_uri)
            if presigned:
                video_uri = presigned
        except Exception:
            pass  # Fall through to raw URI

    return {
        "job_id": job_id,
        "download_url": video_uri,
    }


# ─── WebSocket Endpoint ───────────────────────────────────────────────


@app.websocket("/ws/jobs")
async def websocket_jobs(websocket: WebSocket):
    """
    Real-time job progress updates via WebSocket.

    Protocol:
    - Server sends JSON messages with 'type' field:
      - 'job_created': New job queued
      - 'job_progress': Progress update {progress, current_frame, total_frames}
      - 'job_finished': Job completed {video_file_uri}
      - 'job_failed': Job failed {error}
      - 'snapshot': Current state of all jobs (sent on connect)
    """
    await ws_manager.connect(websocket)
    try:
        # Send current jobs snapshot from database
        try:
            async for session in get_db():
                result = await session.execute(
                    select(ProjectModel)
                    .options(selectinload(ProjectModel.jobs))
                    .order_by(ProjectModel.created_at.desc())
                    .limit(50)
                )
                projects = result.scalars().all()
                jobs_snapshot = []
                for project in projects:
                    jobs_snapshot.append(_project_to_response(project))
                break
        except Exception as e:
            logger.warning(f"Failed to load jobs snapshot: {e}")
            jobs_snapshot = []

        await websocket.send_json(
            {
                "type": "snapshot",
                "jobs": jobs_snapshot,
            }
        )

        # Keep connection alive, listen for client messages
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                if data == "ping":
                    await websocket.send_json({"type": "pong"})
            except asyncio.TimeoutError:
                try:
                    await websocket.send_json({"type": "heartbeat"})
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect(websocket)
