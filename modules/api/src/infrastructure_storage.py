"""
Module: storage.py — MinIO/S3 Storage Integration for API

Tujuan:
    Provide file storage operations for the upload/download API endpoints.

Masalah:
    MVP used in-memory file references. Production needs MinIO/S3 object storage.

Solusi:
    Wrap the existing Adapter_MinIO_S3 for use in API endpoints, with fallback
    to local filesystem when MinIO is unavailable.
"""

import logging
import os
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Default bucket for PSD uploads and rendered outputs
PSD_BUCKET = os.getenv("MINIO_PSD_BUCKET", "psd-uploads")
VIDEO_BUCKET = os.getenv("MINIO_VIDEO_BUCKET", "video-outputs")


def get_storage_adapter():
    """
    Get configured MinIO storage adapter.
    Falls back to local filesystem adapter if MinIO is not available.
    """
    try:
        from src.infrastructure._03_external._03_storage.Adapter_MinIO_S3 import (
            AdapterMinioS3,
        )

        adapter = AdapterMinioS3()
        # Ensure buckets exist
        adapter.ensure_bucket(PSD_BUCKET)
        adapter.ensure_bucket(VIDEO_BUCKET)
        logger.info("✅ MinIO storage adapter initialized")
        return MinIOWrapper(adapter)
    except Exception as e:
        logger.warning(f"MinIO unavailable ({e}), using local filesystem fallback")
        return LocalFallbackStorage()


class LocalFallbackStorage:
    """Fallback storage using local filesystem when MinIO is unavailable."""

    def __init__(self):
        self.base_dir = Path(os.getenv("LOCAL_STORAGE_DIR", "media/storage"))
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def upload_file(
        self, file_data: bytes, bucket: str, key: str, content_type: str = ""
    ) -> str:
        """Upload file to local storage, return URI."""
        dest = self.base_dir / bucket / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(file_data)
        return f"local://{bucket}/{key}"

    def download_file(self, bucket: str, key: str) -> Optional[bytes]:
        """Download file from local storage."""
        path = self.base_dir / bucket / key
        if path.exists():
            return path.read_bytes()
        return None

    def get_presigned_url(
        self, bucket: str, key: str, expires: int = 3600
    ) -> Optional[str]:
        """Return local file path as URL (no presigning for local)."""
        path = self.base_dir / bucket / key
        if path.exists():
            return f"file://{path.absolute()}"
        return None

    def ensure_bucket(self, bucket: str):
        """Ensure local directory exists."""
        (self.base_dir / bucket).mkdir(parents=True, exist_ok=True)


class MinIOWrapper:
    """Wrapper to standardize AdapterMinioS3 interface for the API (bytes upload/download)."""

    def __init__(self, adapter):
        self._adapter = adapter

    def upload_file(
        self, file_data: bytes, bucket: str, key: str, content_type: str = ""
    ) -> str:
        """Upload raw bytes to MinIO and return URI."""
        res = self._adapter.upload_bytes(
            data=file_data,
            bucket_name=bucket,
            object_key=key,
            content_type=content_type,
        )
        if res.get("success"):
            return res.get("uri")
        raise Exception(f"MinIO upload failed: {res.get('error')}")

    def download_file(self, bucket: str, key: str) -> Optional[bytes]:
        """Download bytes from MinIO."""
        return self._adapter.download_bytes(bucket_name=bucket, object_key=key)

    def get_presigned_url(
        self, bucket: str, key: str, expires: int = 3600
    ) -> Optional[str]:
        """Generate presigned URL for MinIO object."""
        return self._adapter.generate_presigned_url(
            bucket_name=bucket,
            object_key=key,
            expiration_seconds=expires,
            method="get_object",
        )


# Singleton
_storage = None


def get_storage():
    """Get or create storage adapter singleton."""
    global _storage
    if _storage is None:
        _storage = get_storage_adapter()
    return _storage
