"""
Module: media_router.py

Tujuan:
    FastAPI Router untuk resource media.

Masalah:
    Pemisahan endpoint API berdasarkan entitas bisnis agar kode mudah dipelihara.

Solusi:
    Mendefinisikan routing, skema request/response, dan memanggil layanan orchestrator yang sesuai.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

router = APIRouter(prefix="/media", tags=["media"])

# Media directory should be configurable, but default to root/media or as per config
MEDIA_DIR = Path("media").resolve()


class FileMetadata(BaseModel):
    name: str
    path: str
    extension: str
    size_bytes: int
    size_human: str
    modified: str
    is_dir: bool


def _format_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


@router.get("/list", response_model=List[FileMetadata])
async def list_media(path: Optional[str] = None):
    """List files in the media directory."""
    target_dir = MEDIA_DIR
    if path:
        clean_path = path.strip("/")
        if clean_path.startswith("media/"):
            clean_path = clean_path[6:]
        target_dir = (MEDIA_DIR / clean_path).resolve()

    if not str(target_dir).startswith(str(MEDIA_DIR)):
        raise HTTPException(status_code=400, detail="Forbidden path")

    if not target_dir.exists():
        return []

    files = []
    for item in target_dir.iterdir():
        if item.name.startswith("."):
            continue
        stats = item.stat()
        files.append(
            FileMetadata(
                name=item.name,
                path=f"/media/{item.relative_to(MEDIA_DIR)}",
                extension=item.suffix,
                size_bytes=stats.st_size,
                size_human=_format_size(stats.st_size),
                modified=datetime.fromtimestamp(stats.st_mtime).isoformat(),
                is_dir=item.is_dir(),
            )
        )
    return sorted(files, key=lambda x: (not x.is_dir, x.name.lower()))


@router.get("/content/{file_path:path}")
async def get_media_content(file_path: str):
    """Serve a file from the media directory."""
    clean_path = file_path.strip("/")
    if clean_path.startswith("media/"):
        clean_path = clean_path[6:]

    file_full_path = (MEDIA_DIR / clean_path).resolve()

    if not str(file_full_path).startswith(str(MEDIA_DIR)):
        raise HTTPException(status_code=403, detail="Access denied")

    if not file_full_path.exists() or not file_full_path.is_file():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(file_full_path)


@router.post("/upload")
async def upload_media(file: UploadFile = File(...)):
    """Upload a PSD file supporting large files via multipart."""
    if not file.filename.endswith(".psd"):
        raise HTTPException(status_code=400, detail="Only PSD files are supported")

    # Save to local temporary directory first before multipart upload to S3
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    temp_file_path = MEDIA_DIR / file.filename

    # Stream to local file to avoid RAM exhaustion
    with open(temp_file_path, "wb") as buffer:
        while chunk := await file.read(1024 * 1024 * 5):  # Read in 5MB chunks
            buffer.write(chunk)

    # Attempt to upload to MinIO/S3 using our MultipartUploader
    import os

    from src.infrastructure._01_platform._01_config.Config_Loader import config
    from src.infrastructure._03_external._03_storage.Uploader_Multipart import (
        MultipartUploader,
    )

    use_s3 = config.get("USE_S3_STORAGE", "false").lower() == "true"

    if use_s3:
        endpoint_url = config.get("MINIO_ENDPOINT_URL", "http://localhost:9000")
        bucket = config.get("MINIO_RAW_BUCKET", "psd-uploads")

        uploader = MultipartUploader(use_minio=True, endpoint_url=endpoint_url)
        object_key = f"uploads/{file.filename}"

        # Upload using multipart strategy
        success = uploader.upload_large_file(
            bucket_name=bucket,
            file_path=str(temp_file_path),
            object_key=object_key,
            part_size_mb=5,
        )

        if success:
            # We can optionally remove the local temp file, or keep it as cache
            try:
                os.remove(temp_file_path)
            except OSError:
                pass

            return {
                "message": "Upload successful (S3 Multipart)",
                "path": f"s3://{bucket}/{object_key}",
                "is_remote": True,
            }
        else:
            raise HTTPException(status_code=500, detail="Failed to upload to S3.")

    # Fallback response for local storage
    return {
        "message": "Upload successful (Local Cache)",
        "path": str(temp_file_path.resolve()),
        "is_remote": False,
    }
