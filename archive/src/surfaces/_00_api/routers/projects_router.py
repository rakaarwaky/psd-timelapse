"""
Module: routers/projects_router.py

Tujuan:
    Projects API endpoints untuk project management

Masalah:
    Butuh API endpoints untuk CRUD operations pada projects

Solusi:
    Implementasi FastAPI router dengan proper authorization dan validation
"""

from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.surfaces._00_api.database import get_db
from src.surfaces._00_api.models import (
    Media,
    Project,
    RenderJob,
)
from src.surfaces._00_api.schemas import (
    ProjectCreate,
    ProjectResponse,
    ProjectUpdate,
)
from src.surfaces._00_api.security import (
    require_user,
)

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> List[ProjectResponse]:
    """
    List all projects for the current user.

    Args:
        skip: Number of projects to skip (pagination)
        limit: Maximum number of projects to return
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of projects
    """
    projects = (
        db.query(Project)
        .filter(Project.user_id == current_user["user_id"], Project.status == "active")
        .offset(skip)
        .limit(limit)
        .all()
    )
    return projects


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> ProjectResponse:
    """
    Get a specific project by ID.

    Args:
        project_id: Project ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        Project details

    Raises:
        HTTPException: If project not found or user doesn't have access
    """
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    return project


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> ProjectResponse:
    """
    Create a new project.

    Args:
        project_data: Project creation data
        db: Database session
        current_user: Current authenticated user

    Returns:
        Created project

    Raises:
        HTTPException: If project creation fails
    """
    project = Project(
        name=project_data.name,
        description=project_data.description,
        user_id=current_user["user_id"],
        status="active",
        settings=project_data.settings.model_dump()
        if hasattr(project_data, "settings") and project_data.settings
        else None,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> ProjectResponse:
    """
    Update a project.

    Args:
        project_id: Project ID
        project_data: Project update data
        db: Database session
        current_user: Current authenticated user

    Returns:
        Updated project

    Raises:
        HTTPException: If project not found or user doesn't have access
    """
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Update fields
    update_data = project_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(project, key, value)

    db.commit()
    db.refresh(project)

    return project


@router.delete("/{project_id}", status_code=status.HTTP_200_OK)
async def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> dict:
    """
    Delete a project (soft delete).

    Marks project as deleted without removing from database.

    Args:
        project_id: Project ID
        db: Database session
        current_user: Current authenticated user

    Raises:
        HTTPException: If project not found or user doesn't have access
    """
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    # Soft delete
    project.status = "deleted"
    db.commit()

    return {"message": "Project deleted successfully"}


@router.get("/{project_id}/media", response_model=List)
async def get_project_media(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> List:
    """
    Get all media files for a project.

    Args:
        project_id: Project ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of media files

    Raises:
        HTTPException: If project not found
    """
    # Check if project exists and user has access
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    media_files = (
        db.query(Media).filter(Media.project_id == project_id, Media.is_active).all()
    )

    return media_files


@router.get("/{project_id}/renders", response_model=List)
async def get_project_renders(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_user),
) -> List:
    """
    Get all render jobs for a project.

    Args:
        project_id: Project ID
        db: Database session
        current_user: Current authenticated user

    Returns:
        List of render jobs

    Raises:
        HTTPException: If project not found
    """
    # Check if project exists and user has access
    project = (
        db.query(Project)
        .filter(Project.id == project_id, Project.user_id == current_user["user_id"])
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Project not found"
        )

    render_jobs = (
        db.query(RenderJob)
        .filter(RenderJob.project_id == project_id)
        .order_by(RenderJob.created_at.desc())
        .all()
    )

    # Augment with Presigned URLs if using S3
    from src.infrastructure._01_platform._01_config.Config_Loader import config
    from src.infrastructure._03_external._03_storage.Generator_PresignedUrl import (
        PresignedURLGenerator,
    )

    use_s3 = config.get("USE_S3_STORAGE", "false").lower() == "true"
    if use_s3 and render_jobs:
        endpoint_url = config.get("MINIO_ENDPOINT_URL", "http://localhost:9000")
        generator = PresignedURLGenerator(use_minio=True, endpoint_url=endpoint_url)

        for job in render_jobs:
            if job.output_path and job.output_path.startswith("s3://"):
                # Parse s3://bucket/key
                try:
                    parts = job.output_path[5:].split("/", 1)
                    if len(parts) == 2:
                        bucket, key = parts
                        presigned_data = generator.generate_presigned_url(
                            bucket, key, expiration_minutes=60
                        )
                        if "url" in presigned_data:
                            # We dynamically inject this property for the response
                            # Assuming the response model (List of whatever) can handle extra fields or ignores them if not strictly defined.
                            setattr(job, "download_url", presigned_data["url"])
                except Exception:
                    pass

    return render_jobs


__all__ = ["router"]
