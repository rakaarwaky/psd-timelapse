"""
Module: providers/local.py

Tujuan:
    Implementasi IStorageProvider menggunakan filesystem lokal.

Masalah:
    Dibutuhkan penyimpanan file di disk lokal untuk lingkungan development atau deployment on-premise tanpa cloud storage.

Solusi:
    LocalStorageProvider menggunakan library 'os' dan 'shutil' untuk mensimulasikan penyimpanan objek di folder lokal yang ditentukan.
"""

import shutil
from pathlib import Path

from modules.system.src.infrastructure_structured_logger import Logger_Structured

from .protocols import IStorageProvider

logger = Logger_Structured(__name__)


class LocalStorageProvider(IStorageProvider):
    """Local filesystem storage provider."""

    def __init__(self, base_path: str = "./media/storage"):
        self.base_path = Path(base_path).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)
        logger.info(
            f"LocalStorageProvider initialized with base path: {self.base_path}"
        )

    def _get_full_path(self, storage_path: str) -> Path:
        """Convert storage path to full local filesystem path."""
        # Remove leading slash if present
        clean_path = storage_path.lstrip("/")
        return self.base_path / clean_path

    def upload(self, source_path: str, destination_path: str) -> bool:
        """Copy file from source_path to destination_path within base_path."""
        try:
            src = Path(source_path)
            dst = self._get_full_path(destination_path)

            # Ensure destination directory exists
            dst.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(src, dst)
            logger.info(f"Uploaded {source_path} to {destination_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to upload {source_path}: {e}")
            return False

    def download(self, source_path: str, destination_path: str) -> bool:
        """Copy file from storage to local destination."""
        try:
            src = self._get_full_path(source_path)
            dst = Path(destination_path)

            # Ensure destination directory exists
            dst.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy2(src, dst)
            logger.info(f"Downloaded {source_path} to {destination_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to download {source_path}: {e}")
            return False

    def exists(self, path: str) -> bool:
        """Check if file exists in storage."""
        full_path = self._get_full_path(path)
        return full_path.exists()

    def delete(self, path: str) -> bool:
        """Delete file from storage."""
        try:
            full_path = self._get_full_path(path)
            if full_path.exists():
                full_path.unlink()
                logger.info(f"Deleted {path}")
                return True
            return False

        except Exception as e:
            logger.error(f"Failed to delete {path}: {e}")
            return False

    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Return local file URL."""
        full_path = self._get_full_path(path)
        # Return file URI for local storage
        return f"file://{full_path}"
