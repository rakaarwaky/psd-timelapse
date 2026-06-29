"""
Module: renders_router.py

Tujuan:
    FastAPI Router untuk resource renders.

Masalah:
    Pemisahan endpoint API berdasarkan entitas bisnis agar kode mudah dipelihara.

Solusi:
    Mendefinisikan routing, skema request/response, dan memanggil layanan orchestrator yang sesuai.
"""

import json
import os
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.models import (
    Media,
    Project,
    RenderJob,
)
from src.surfaces._00_api.schemas import (
    MessageResponse,
    RenderResponse,
    RenderStart,
)
from src.surfaces._00_api.security import (
    require_user,
)

router = APIRouter(prefix="/api/renders", tags=["Rendering"])


@router.post(
    "/start", response_model=RenderResponse, status_code=status.HTTP_201_CREATED
)
async def start_render(
    render_data: RenderStart,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> RenderResponse:
    """
    Start a new render job.

    Submits a rendering task to the background queue.

    Args:
        render_data: Render job configuration
        background_tasks: FastAPI background tasks
        db: Database session
        current_user: Current authenticated user

    Returns:
        Created render job

    Raises:
        HTTPException: If project not found
    """
    # Verify project exists and user has access
    project = (
        db.query(Project)
        .filter(
            Project.id == render_data.project_id,
            Project.user_id == current_user["user_id"],
        )
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Create render job
    render_job = RenderJob(
        project_id=render_data.project_id,
        status="pending",
        progress=0.0,
        config=json.dumps(render_data.config.model_dump()),
        output_path=None,
        error_message=None,
        started_at=None,
        completed_at=None,
    )

    db.add(render_job)
    db.commit()
    db.refresh(render_job)

    # Fetch PSD filepath
    media = db.query(Media).filter(Media.project_id == project.id).first()
    psd_path = media.file_path if media and media.file_path else "unknown.psd"

    # Enqueue to RQ Worker via Redis
    import redis
    from rq import Queue

    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379")
    redis_conn = redis.from_url(redis_url)
    render_queue = Queue("render_queue", connection=redis_conn)

    render_queue.enqueue(
        "src.bootstrap._02_production.worker_main.render_job_handler",
        kwargs={
            "project_id": str(render_job.project_id),
            "job_id": str(render_job.id),
            "psd_uri": psd_path,
            "render_config": render_data.config.model_dump(),
        },
        job_id=f"render_{render_job.id}",
        job_timeout=3600,
    )

    return render_job


@router.get("", response_model=List[RenderResponse])
async def list_renders(
    skip: int = 0,
    limit: int = 100,
    status_filter: str = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> List[RenderResponse]:
    """
    List all render jobs for the current user.

    Args:
        skip: Number of renders to skip (pagination)
        limit: Maximum number of renders to return
        status_filter: Optional filter by status (pending, running, completed, failed)
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of render jobs
    """
    query = (
        db.query(RenderJob)
        .join(Project)
        .filter(Project.user_id == current_user["user_id"])
    )

    if status_filter:
        query = query.filter(RenderJob.status == status_filter)

    renders = (
        query.order_by(RenderJob.created_at.desc()).offset(skip).limit(limit).all()
    )

    return renders


@router.get("/{render_id}", response_model=RenderResponse)
async def get_render(
    render_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> RenderResponse:
    """
    Get a specific render job by ID.

    Args:
        render_id: Render job ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        Render job details

    Raises:
        HTTPException: If render not found or user doesn't have access
    """
    render = (
        db.query(RenderJob)
        .join(Project)
        .filter(RenderJob.id == render_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Render job not found"
        )

    return render


@router.post("/{render_id}/stop", response_model=MessageResponse)
async def stop_render(
    render_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> MessageResponse:
    """
    Stop a running render job.

    Args:
        render_id: Render job ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        Success message

    Raises:
        HTTPException: If render not found or not running
    """
    render = (
        db.query(RenderJob)
        .join(Project)
        .filter(RenderJob.id == render_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Render job not found"
        )

    if render.status not in ["pending", "running"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot stop render with status: {render.status}",
        )

    # Mark as cancelled
    render.status = "cancelled"
    render.completed_at = datetime.now(timezone.utc)
    db.commit()

    return {"message": "Render job cancelled successfully"}


@router.get("/{render_id}/frames", response_model=List)
async def list_render_frames(
    render_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> List:
    """
    List generated frames for a render job.

    Args:
        render_id: Render job ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of frame files

    Raises:
        HTTPException: If render not found

    Note:
        This is a placeholder. In production, frames would be stored in storage and listed.
    """
    # Verify render exists and user has access
    render = (
        db.query(RenderJob)
        .join(Project)
        .filter(RenderJob.id == render_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Render job not found"
        )

    # Placeholder: return empty list
    # In production, this would query storage for actual frame files
    return []


@router.delete("/{render_id}", status_code=status.HTTP_200_OK)
async def delete_render(
    render_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> dict:
    """
    Delete a render job.

    Args:
        render_id: Render job ID
        db: Database session
        current_user: Current authenticated user

    Raises:
        HTTPException: If render not found or user doesn't have access
    """
    render = (
        db.query(RenderJob)
        .join(Project)
        .filter(RenderJob.id == render_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not render:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Render job not found"
        )

    db.delete(render)
    db.commit()

    return {"message": "Render job deleted successfully"}


__all__ = ["router"]
