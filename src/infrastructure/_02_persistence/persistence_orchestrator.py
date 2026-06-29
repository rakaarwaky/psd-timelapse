"""
Module: Persistence_Orchestrator.py

Tujuan:
    Inisialisasi dan orkestrasi internal layer Persistence.

Masalah:
    Kompabilitas inisialisasi antara berbagai komponen persistence (DB manager, encryption, dll) saat startup aplikasi.

Solusi:
    Implementasi orchestrator yang mengatur urutan inisialisasi db_manager dan encryption_service serta mengekspornya ke bootstrap.
"""

import asyncio
from typing import Any, Dict

from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    LogEvent,
    logger,
)
from src.infrastructure._02_persistence._01_foundations.database_manager import (
    db_manager,
)
from src.infrastructure._02_persistence._01_foundations.encryption_service import (
    encryption_service,
)
from src.infrastructure._02_persistence._03_connections.transaction_manager import (
    TransactionManager,
)
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator

MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2


class PersistenceOrchestrator(InfraOrchestrator):
    """
    Orchestrator for Persistence Layer.
    Handles Database Connections and Transaction Management.
    """

    async def initialize(self) -> Dict[str, Any]:
        logger.info(
            "Initializing Persistence Layer...",
            extra={"event": LogEvent.SYSTEM_STARTUP},
        )

        # Initialize Database Manager with retry logic
        db_initialized = False
        last_error = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                db_manager.initialize()

                # Verify connection is actually working
                pool_status = await asyncio.to_thread(db_manager.get_pool_status)
                logger.info(
                    f"Persistence Pool Status: {pool_status['status']}",
                    extra={"event": LogEvent.SYSTEM_INFO},
                )
                db_initialized = True
                break

            except Exception as e:
                last_error = e
                logger.warning(
                    f"Database connection attempt {attempt}/{MAX_RETRIES} failed: {e}",
                    extra={"event": LogEvent.SYSTEM_WARNING},
                )
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(RETRY_DELAY_SECONDS * attempt)

        if not db_initialized:
            logger.error(
                f"Database initialization failed after {MAX_RETRIES} attempts: {last_error}",
                extra={"event": LogEvent.SYSTEM_ERROR},
            )

        # Initialize encryption service (non-critical, best-effort)
        try:
            encryption_service.initialize()
        except Exception as e:
            logger.warning(
                f"Encryption service initialization failed (non-critical): {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )

        return {
            "db_manager": db_manager if db_initialized else None,
            "transaction_manager": TransactionManager if db_initialized else None,
            "db_healthy": db_initialized,
        }

    async def shutdown(self) -> None:
        logger.info(
            "Shutting down Persistence Layer...",
            extra={"event": LogEvent.SYSTEM_SHUTDOWN},
        )
        try:
            await db_manager.close()
        except Exception as e:
            logger.warning(
                f"Error during persistence shutdown: {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )
