"""
Module: jobs_router.py

Tujuan:
    FastAPI Router untuk resource jobs.

Masalah:
    Pemisahan endpoint API berdasarkan entitas bisnis agar kode mudah dipelihara.

Solusi:
    Mendefinisikan routing, skema request/response, dan memanggil layanan orchestrator yang sesuai.
"""

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.models import (
    Media,
    Project,
    RenderJob,
)
from src.surfaces._00_api.routers.engine_router import (
    ProgressResponse,
    _active_jobs,
    _run_render,
)
from src.surfaces._00_api.schemas import (
    RenderResponse,
)


async def mock_require_user() -> dict:
    return {"user_id": 1, "username": "test_user"}


router = APIRouter(prefix="/api/jobs", tags=["Jobs"])

MEDIA_DIR = Path("storage/uploads").resolve()
OUTPUT_DIR = Path("storage/renders").resolve()

# Ensure directories exist
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_job(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    config: str = Form(..., description="JSON string of rendering config"),
    db: Session = Depends(get_db),
    current_user: dict = Depends(mock_require_user),
) -> RenderResponse:
    """
    Create a new render job by uploading a PSD file and providing configuration.
    """
    if not file.filename.endswith(".psd"):
        raise HTTPException(status_code=400, detail="Only PSD files are supported")

    # 1. Parse config
    try:
        config_data = json.loads(config)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid config JSON")

    # 2. Save uploaded PSD file
    file_id = str(uuid.uuid4())
    safe_filename = f"{file_id}_{file.filename}"
    file_path = MEDIA_DIR / safe_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 3. Create Project & Media in DB
    project = Project(
        name=f"Render Job {file.filename}",
        description="Auto-generated project for direct render job",
        user_id=current_user["user_id"],
        status="active",
    )
    db.add(project)
    db.commit()
    db.refresh(project)

    media = Media(
        project_id=project.id,
        user_id=current_user["user_id"],
        filename=file.filename,
        file_path=str(file_path),
        file_size=file.size or 0,
        mime_type="application/x-photoshop",
    )
    db.add(media)
    db.commit()

    # 4. Create RenderJob in DB
    render_job = RenderJob(
        project_id=project.id,
        status="queued",
        progress=0.0,
        config=json.dumps(config_data),
    )
    db.add(render_job)
    db.commit()
    db.refresh(render_job)

    # 5. Dispatch rendering
    import os

    use_worker = (
        os.environ.get("USE_WORKER", "false").lower() == "true"
        or os.environ.get("APP_MODE", "") == "production"
    )

    output_path = OUTPUT_DIR / f"{render_job.id}_output.mp4"
    job_id_str = str(render_job.id)

    if use_worker:
        # Enqueue job to Redis (worker container handles it)
        import redis
        from rq import Queue

        redis_host = os.environ.get("REDIS_HOST", "localhost")
        redis_port = os.environ.get("REDIS_PORT", "6379")
        redis_url = os.environ.get("REDIS_URL", f"redis://{redis_host}:{redis_port}/0")

        redis_conn = redis.from_url(redis_url)
        q = Queue("render_queue", connection=redis_conn)

        q.enqueue(
            "src.bootstrap._02_production.worker_main.render_job_handler",
            kwargs={
                "project_id": str(project.id),
                "job_id": job_id_str,
                "psd_uri": str(file_path),
                "render_config": config_data,
            },
            job_timeout=3600,  # 1 hour max
        )

        # We don't track in _active_jobs because the worker is external
    else:
        # Fallback to local background tasks
        engine = getattr(request.app.state, "engine", None)
        if engine is None:
            render_job.status = "failed"
            render_job.error_message = "Render engine not initialized"
            db.commit()
            raise HTTPException(status_code=503, detail="Render engine not initialized")

        from src.core._01_taxonomy._01_value_objects._04_temporal import (
            SequencingStrategy,
        )
        from src.core._01_taxonomy._01_value_objects._10_config import ProducerConfig

        try:
            strategy_name = config_data.get("strategy", "staggered").upper()
            strategy = SequencingStrategy[strategy_name]
        except KeyError:
            strategy = SequencingStrategy.STAGGERED

        producer_cfg = ProducerConfig(
            output_path=str(output_path),
            fps=int(config_data.get("fps", 30)),
            width=int(config_data.get("width", 1080)),
            height=int(config_data.get("height", 1920)),
            strategy=strategy,
            use_gpu=bool(config_data.get("use_gpu", False)),
        )

        from src.surfaces._00_api.routers.engine_router import _default_job_state

        _active_jobs[job_id_str] = _default_job_state(str(output_path))

        background_tasks.add_task(
            _run_render, engine, str(file_path), producer_cfg, job_id_str
        )

    # Update DB representation
    render_job.status = "running" if not use_worker else "queued"
    render_job.output_path = str(output_path)
    render_job.started_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "status": "started" if not use_worker else "queued",
        "message": "Render job initiated successfully",
        "job_id": job_id_str,
        "output_path": str(output_path),
    }


@router.get("/{job_id}", response_model=ProgressResponse)
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Get job status/progress. Priority given to in-memory tracking if running.
    """
    job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found in DB")

    # Check real-time tracking (engine memory state)
    if job_id in _active_jobs:
        p = _active_jobs[job_id]

        # Mirror completed status to DB explicitly
        if p.get("status") == "completed" and job.status != "completed":
            job.status = "completed"
            job.progress = 100.0
            job.completed_at = datetime.now(timezone.utc)
            db.commit()

        elif p.get("status") == "failed" and job.status != "failed":
            job.status = "failed"
            job.error_message = p.get("error", "Unknown engine failure")
            db.commit()

        return ProgressResponse(
            status=str(p.get("status", "unknown")),
            state=str(p.get("state", "UNKNOWN")),
            current_frame=int(p.get("current_frame", 0)),
            total_frames=int(p.get("total_frames", 0)),
            progress_percent=float(p.get("progress_percent", 0.0)),
            message=str(p.get("message", "")),
        )

    # Fallback to pure DB state if not in active tracking
    return ProgressResponse(
        status=job.status,
        state=job.status.upper(),
        current_frame=0,
        total_frames=0,
        progress_percent=float(job.progress),
        message=f"DB State: {job.status}",
    )


@router.get("/{job_id}/download")
async def download_job_output(job_id: str, db: Session = Depends(get_db)):
    """
    Download the generated MP4 file.
    If S3 storage is enabled and the output is in S3, redirects to a pre-signed URL.
    Otherwise serves the local file.
    """
    job = db.query(RenderJob).filter(RenderJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    if job.status != "completed":
        raise HTTPException(
            status_code=409, detail=f"Job not completed yet (status={job.status})"
        )

    output_path = str(job.output_path or "")
    if not output_path:
        raise HTTPException(status_code=404, detail="Output file path is empty")

    if output_path.startswith("s3://") or output_path.startswith("local://"):
        # Handle remote storage
        from src.surfaces._00_api.storage import get_storage

        storage = get_storage()
        try:
            # parse s3://bucket/key
            uri_without_scheme = output_path.split("://", 1)[1]
            bucket, key = uri_without_scheme.split("/", 1)

            # Generate redirect URL
            url = storage.get_presigned_url(bucket=bucket, key=key)
            if url:
                if url.startswith("file://"):
                    from fastapi.responses import FileResponse

                    local_path = url[7:]
                    return FileResponse(
                        Path(local_path),
                        media_type="video/mp4",
                        filename=Path(local_path).name,
                    )

                from fastapi.responses import RedirectResponse

                return RedirectResponse(url=url, status_code=307)
            else:
                raise HTTPException(
                    status_code=500, detail="Failed to generate download URL"
                )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    else:
        # Serve local file directly
        output_file = Path(output_path)
        if not output_file.exists() or not output_file.is_file():
            raise HTTPException(status_code=404, detail="Local output file not found")

        from fastapi.responses import FileResponse

        return FileResponse(
            output_file, media_type="video/mp4", filename=output_file.name
        )


__all__ = ["router"]
