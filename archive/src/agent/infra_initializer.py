"""
Module: infra_initializer.py

Tujuan:
    Inisialisasi teknis seluruh modul infrastruktur.

Masalah:
    Setiap modul teknis (Database, Redis, S3, Logging) memiliki cara inisialisasi yang berbeda-beda.

Solusi:
    Menyediakan fungsi terpusat untuk memanggil orkestrator setiap modul infrastruktur dalam urutan yang benar.
"""

from typing import Any, Dict, List, Optional

from src.infrastructure._01_platform._01_config.Config_Loader import config
from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    LogEvent,
    logger,
)
from src.infrastructure._01_platform.orchestrator import PlatformOrchestrator
from src.infrastructure._02_persistence import PersistenceOrchestrator
from src.infrastructure._03_external.external_orchestrator import ExternalOrchestrator
from src.infrastructure._04_messaging.messaging_orchestrator import (
    MessagingOrchestrator,
)
from src.infrastructure._05_filesystem.Filesystem_Orchestrator import (
    FilesystemOrchestrator,
)
from src.infrastructure._06_scheduling.Scheduling_Orchestrator import (
    SchedulingOrchestrator,
)
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator


class InfrastructureContainer:
    """Container for initialized infrastructure services."""

    def __init__(self):
        self.services: Dict[str, Any] = {}
        self.orchestrators: List[InfraOrchestrator] = []

        # Shortcuts for common services (for backward compatibility)
        self.config = config
        self.logger = logger
        self.db = None
        self.event_bus = None
        self.pubsub = None
        self.queue = None
        self.storage = None
        self.scheduler = None
        self.delayed_queue = None

        # Library Ports (Abstracted)
        self.image_lib = None
        self.array_math = None
        self.psd_reader = None

        # Port Adapters
        self.video_port = None
        self.storage_port = None
        self.time_port = None
        self.system_monitor = None
        self.logger_port = None

        # External Services
        self.email_service = None


async def initialize_infrastructure() -> InfrastructureContainer:
    """
    Initialize all infrastructure components using Orchestrators.

    Returns:
        InfrastructureContainer: Ready-to-use infrastructure services.
    """
    container = InfrastructureContainer()
    logger.info(
        "Initializing Infrastructure via Orchestrators...",
        extra={"event": LogEvent.SYSTEM_STARTUP},
    )

    # Define Orchestration Order
    orchestrators: List[InfraOrchestrator] = [
        PlatformOrchestrator(),
        PersistenceOrchestrator(),
        ExternalOrchestrator(),
        MessagingOrchestrator(),
        FilesystemOrchestrator(),
        SchedulingOrchestrator(),
    ]

    container.orchestrators = orchestrators

    current_module = "Initialization"
    try:
        for orchestrator in orchestrators:
            current_module = orchestrator.__class__.__name__
            logger.info(
                f"▶️ Starting {current_module}...", extra={"event": LogEvent.SYSTEM_INFO}
            )

            components = await orchestrator.initialize()
            container.services.update(components)

            logger.info(
                f"✅ {current_module} Ready", extra={"event": LogEvent.SYSTEM_INFO}
            )

        # Map generic services to container properties for backward compatibility
        container.db = container.services.get("db_manager")
        container.event_bus = container.services.get("event_bus")
        container.pubsub = container.services.get("pubsub")
        container.queue = container.services.get("queue")
        container.storage = container.services.get("storage")
        container.scheduler = container.services.get("scheduler")
        container.delayed_queue = container.services.get("delayed_queue")

        # Map Library Ports
        container.image_lib = container.services.get("image_lib")
        container.array_math = container.services.get("array_math")
        container.psd_reader = container.services.get("psd_reader")

        # Map Port Adapters
        container.video_port = container.services.get("video_port")
        container.storage_port = container.services.get("storage_port")
        container.time_port = container.services.get("time_port")
        container.system_monitor = container.services.get("system_monitor")
        container.logger_port = container.services.get("logger_port")

        # Map External Services
        container.email_service = container.services.get("email_service")

        logger.info(
            "🚀 Infrastructure fully initialized",
            extra={"event": LogEvent.SYSTEM_STARTUP},
        )
        return container

    except Exception as e:
        logger.error(
            "❌ Infrastructure initialization failed",
            extra={"event": LogEvent.SYSTEM_ERROR},
            exc_info=True,
        )

        # Superpower Error Messaging
        try:
            from rich.console import Console
            from rich.panel import Panel
            from rich.markdown import Markdown
            from rich.traceback import Traceback

            console = Console()
            error_msg = f"# 🚨 Infrastructure Critical Failure\n\n**Module:** {current_module}\n**Error:** {str(e)}\n\nThe system cannot continue because a critical infrastructure component failed to initialize."

            console.print(
                Panel(
                    Markdown(error_msg),
                    title="[bold red]System Panic[/bold red]",
                    border_style="red",
                )
            )
            # console.print(Traceback()) # Optional: Print rich traceback
        except ImportError:
            pass  # Fallback if rich is not available

        raise


async def shutdown_infrastructure(container: InfrastructureContainer):
    """Gracefully shutdown infrastructure in reverse order."""
    logger.info(
        "Shutting down Infrastructure...", extra={"event": LogEvent.SYSTEM_SHUTDOWN}
    )

    # Shutdown in reverse order
    for orchestrator in reversed(container.orchestrators):
        try:
            await orchestrator.shutdown()
        except Exception as e:
            logger.error(f"Error shutting down {orchestrator.__class__.__name__}: {e}")

    logger.info(
        "👋 Infrastructure shutdown complete", extra={"event": LogEvent.SYSTEM_SHUTDOWN}
    )
