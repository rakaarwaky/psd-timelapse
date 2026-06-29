"""
Module: pool_manager.py

Tujuan:
    Manajemen pool koneksi tingkat lanjut dengan monitoring.

Masalah:
    Perlunya pelacakan klien yang meminjam koneksi dan metrik penggunaan pool (peak connections, dll).

Solusi:
    Implementasi ConnectionPoolManager yang membungkus db_manager dengan fitur tracking active_connections dan statistik penggunaan.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import Dict

from sqlalchemy.ext.asyncio import AsyncSession

# Import from Platform
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    Logger_Structured,
)

from .._01_foundations.database_manager import db_manager

logger = Logger_Structured(__name__)


class ConnectionPoolManager:
    """Advanced pool manager with client tracking and metrics."""

    def __init__(self):
        self.active_connections: Dict[str, AsyncSession] = {}
        self.stats = {
            "borrowed": 0,
            "returned": 0,
            "wait_timeouts": 0,
            "peak_connections": 0,
        }
        self._lock = asyncio.Lock()

    @asynccontextmanager
    async def acquire_connection(self, client_id: str = "default"):
        """Acquire a connection from the pool with tracking."""
        start_time = asyncio.get_event_loop().time()

        async with self._lock:
            session_gen = db_manager.get_session()
            session = await session_gen.__anext__()

            self.active_connections[client_id] = session
            self.stats["borrowed"] += 1
            self.stats["peak_connections"] = max(
                self.stats["peak_connections"], len(self.active_connections)
            )
            logger.info(
                f"🚕 Connection borrowed by {client_id}",
                extra={
                    "client_id": client_id,
                    "active_connections": len(self.active_connections),
                    "stats": self.stats.copy(),
                },
            )

        try:
            yield session
        finally:
            async with self._lock:
                if client_id in self.active_connections:
                    session = self.active_connections.pop(client_id)
                    await session.close()
                    self.stats["returned"] += 1
                    elapsed = asyncio.get_event_loop().time() - start_time
                    logger.info(
                        f"🚕 Connection returned by {client_id} (duration: {elapsed:.2f}s)",
                        extra={
                            "client_id": client_id,
                            "duration_seconds": round(elapsed, 2),
                            "active_connections": len(self.active_connections),
                            "stats": self.stats.copy(),
                        },
                    )

    def get_pool_metrics(self) -> dict:
        """Get pool metrics for monitoring."""
        pool_status = db_manager.get_pool_status()
        metrics = {
            **pool_status,
            "active_clients": len(self.active_connections),
            "stats": self.stats,
            "clients": list(self.active_connections.keys()),
        }
        logger.debug("Pool metrics retrieved", extra={"metrics": metrics})
        return metrics


# Singleton
pool_manager = ConnectionPoolManager()
