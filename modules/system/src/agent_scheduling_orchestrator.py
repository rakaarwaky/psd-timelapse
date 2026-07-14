"""
Module: Scheduling_Orchestrator.py

Tujuan:
    Orchestrator untuk Layer Scheduling (Varian penamaan).

Masalah:
    Manajemen lifecycle terpusat untuk layanan penjadwalan.

Solusi:
    Inisialisasi SchedulerService dan Worker Queue pendukung.
"""

from typing import Dict, Any, Optional
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    logger,
    LogEvent,
)
from src.infrastructure._06_scheduling._01_cron.Scheduler_Service import (
    SchedulerService,
)


class SchedulingOrchestrator(InfraOrchestrator):
    """
    Orchestrator for Scheduling Layer.
    Handles Cron Jobs and Delayed Tasks.
    """

    def __init__(self):
        self.scheduler: Optional[SchedulerService] = None

    async def initialize(self) -> Dict[str, Any]:
        logger.info(
            "Initializing Scheduling Layer...", extra={"event": LogEvent.SYSTEM_STARTUP}
        )

        try:
            self.scheduler = SchedulerService()

            # Start scheduler (auto-initializes)
            self.scheduler.start()
            logger.info("Scheduler started", extra={"event": LogEvent.SYSTEM_INFO})

            return {"scheduler": self.scheduler}
        except Exception as e:
            logger.warning(
                f"Failed to initialize scheduling (Redis might be down): {e}",
                extra={"event": LogEvent.SYSTEM_WARNING},
            )
            return {}

    async def shutdown(self) -> None:
        logger.info(
            "Shutting down Scheduling Layer...",
            extra={"event": LogEvent.SYSTEM_SHUTDOWN},
        )
        if self.scheduler:
            self.scheduler.stop()
