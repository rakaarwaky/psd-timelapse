"""
Module: Filesystem_Orchestrator.py

Tujuan:
    Orchestrator untuk Layer Filesystem (Varian penamaan).

Masalah:
    Penyediaan akses terpusat ke provider penyimpanan objek.

Solusi:
    Menangani setup awal provider storage (S3/Local) berdasarkan konfigurasi sistem.
"""

from typing import Dict, Any
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    logger,
    LogEvent,
)
from src.infrastructure._05_filesystem import get_storage_provider


class FilesystemOrchestrator(InfraOrchestrator):
    """
    Orchestrator for Filesystem Layer.
    Handles Object Storage (S3/Local).
    """

    async def initialize(self) -> Dict[str, Any]:
        logger.info(
            "Initializing Filesystem Layer...", extra={"event": LogEvent.SYSTEM_STARTUP}
        )

        storage_provider = get_storage_provider()
        provider_type = type(storage_provider).__name__

        logger.info(
            f"Storage Provider: {provider_type}", extra={"event": LogEvent.SYSTEM_INFO}
        )

        return {"storage": storage_provider}

    async def shutdown(self) -> None:
        logger.info(
            "Shutting down Filesystem Layer...",
            extra={"event": LogEvent.SYSTEM_SHUTDOWN},
        )
