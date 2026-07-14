"""
Module: platform_orchestrator.py

Purpose:
    Initialization and orchestration of all platform components.

Problem:
    Dependency of initialization order between configuration, logging, and telemetry during startup.

Solution:
    PlatformOrchestrator that arranges setup order and exports adapter ports to the main system.
"""

from typing import Dict, Any
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator  # UNRESOLVED
from modules.system.src.infrastructure_env import config
from modules.system.src.capabilities_render_job import logger
from modules.system.src.infrastructure_structured_logger import LogEvent
from src.infrastructure._01_platform._02_observability import telemetry  # UNRESOLVED


class PlatformOrchestrator(InfraOrchestrator):
    """
    Orchestrator for Platform Infrastructure.
    Handles Config, Logging, Telemetry, Integrity, and Sanitation.
    """

    async def initialize(self) -> Dict[str, Any]:
        logger.info(
            "Initializing Platform Layer...", extra={"event": LogEvent.SYSTEM_STARTUP}
        )

        # 1. Config is already loaded on import, but we can validate it here if needed
        env = config.get("NODE_ENV", "development")

        # 2. Telemetry
        telemetry.initialize("psd-timelapse-service")

        # 3. Time Port
        from modules.system.src.infrastructure_time_system_adapter import SystemTimeAdapter

        time_port = SystemTimeAdapter()

        # 4. System Monitor
        from modules.system.src.infrastructure_system_monitor_adapter import PsutilSystemMonitor

        system_monitor = PsutilSystemMonitor()

        # 5. Logger Port (domain-facing wrapper)
        from modules.system.src.infrastructure_logger_adapter import StructuredLoggerAdapter

        logger_port = StructuredLoggerAdapter(logger)

        # 6. Component Dictionary
        return {
            "config": config,
            "logger": logger,
            "telemetry": telemetry,
            "time_port": time_port,
            "system_monitor": system_monitor,
            "logger_port": logger_port,
        }

    async def shutdown(self) -> None:
        logger.info(
            "Shutting down Platform Layer...", extra={"event": LogEvent.SYSTEM_SHUTDOWN}
        )
        telemetry.shutdown()
