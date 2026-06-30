"""
Module: contract_protocols.py

Tujuan:
    Consolidated protocol definitions for the system module.
    Facade internal untuk impor dari Core ke berbagai modul.

Masalah:
    Menghindari circular dependency dengan menyediakan titik akses terpusat untuk kontrak.

Solusi:
    Menggabungkan protocol definitions untuk filesystem, messaging, scheduling, dan persistence.
"""

from typing import Protocol, Optional

# From contract_filesystem_protocol.py - Facade for Filesystem module
# (empty - placeholder for future filesystem contracts)

# From contract_messaging_protocol.py - Facade for Messaging module
# (empty - placeholder for future messaging contracts)

# From contract_scheduling_protocol.py - Facade for Scheduling module
# (empty - placeholder for future scheduling contracts)

# From contract_persistence_protocol.py - Facade for Persistence module
from src.infrastructure._02_persistence._03_orm.models.base import Base


class BrushToolFactoryProtocol:
    pass


class CanvasStateProtocol:
    pass


class ImageProcessorProtocol:
    pass


class IStorageProvider(Protocol):
    """Interface for storage providers."""

    def upload(self, source_path: str, destination_path: str) -> bool:
        """Upload a file from source_path to destination_path."""
        ...

    def download(self, source_path: str, destination_path: str) -> bool:
        """Download a file from source_path to destination_path."""
        ...

    def exists(self, path: str) -> bool:
        """Check if a file exists at the given path."""
        ...

    def delete(self, path: str) -> bool:
        """Delete a file at the given path."""
        ...

    def get_url(self, path: str, expiry_minutes: int = 5) -> str:
        """Get a URL for the file (presigned for S3, local path for local)."""
        ...


__all__ = [
    # Persistence exports
    "Base",
    # Storage protocol
    "IStorageProvider",
]
