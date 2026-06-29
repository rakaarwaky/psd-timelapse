"""
Module: external_orchestrator.py

Purpose:
    Main orchestrator for External Infrastructure Layer.

Problem:
    Lifecycle management and initialization of various adapters (Video, Storage, Comm, Libs) must be organized and controllable from a single point.

Solution:
    ExternalOrchestrator manages singleton port initialization, adapter configuration, and shutdown process for all external modules.
"""

import inspect
from typing import Any, Dict

from src.infrastructure._01_platform._02_observability.Logger_Structured import (
    LogEvent,
    logger,
)
from src.infrastructure.infrastructure_orchestrator import InfraOrchestrator


class ExternalOrchestrator(InfraOrchestrator):
    """
    Orchestrator for External Integrations.
    Handles Video Rendering, Storage, Communication, and Code Libraries.
    """

    def __init__(self) -> None:
        self._email_service: Any | None = None

    async def initialize(self) -> Dict[str, Any]:
        """Initialize all external adapters."""
        logger.info(
            "Initializing External Layer...", extra={"event": LogEvent.SYSTEM_STARTUP}
        )

        # 1. Video Port (FFmpeg)
        from src.infrastructure._03_external._01_render.Adapter_Video_FFmpeg import (
            FFmpegVideoAdapter,
        )

        video_port = FFmpegVideoAdapter()

        # 2. Storage (Local FS - MinIO adapter optional)
        from src.infrastructure._03_external._03_storage.Adapter_Local_FS import (
            AdapterLocalFS,
        )

        storage_port = AdapterLocalFS()

        # 3. Communication
        from src.infrastructure._03_external._05_communication.Adapter_Email_SendGrid import (
            SendGridAdapter,
        )
        from src.infrastructure._03_external._05_communication.Service_Email_Resilient import (
            RateLimitedEmailAdapter,
        )

        email_adapter = SendGridAdapter()
        email_service = RateLimitedEmailAdapter(email_adapter, rate_limit=5.0)
        self._email_service = email_service

        # 4. Code Libraries (Adapters for PSD processing)
        from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Modeler import (
            AdapterPillowModeler,
        )
        from src.infrastructure._03_external._07_libraries.numpy_adapter import (
            NumpyMathAdapter,
        )
        from src.infrastructure._03_external._07_libraries.pillow_adapter import (
            PillowImageAdapter,
        )
        from src.infrastructure._03_external._07_libraries.psd_tools_adapter import (
            PsdToolsAdapter,
        )

        image_lib = PillowImageAdapter()
        array_math = NumpyMathAdapter()
        psd_reader = PsdToolsAdapter()
        ui_renderer = AdapterPillowModeler()

        logger.info(
            "External Layer initialized", extra={"event": LogEvent.SYSTEM_STARTUP}
        )

        return {
            # Video
            "video_port": video_port,
            # Storage
            "storage_port": storage_port,
            # Communication
            "email_adapter": email_adapter,
            "email_service": email_service,
            # Library Ports
            "image_lib": image_lib,
            "array_math": array_math,
            "psd_reader": psd_reader,
            "ui_renderer": ui_renderer,
        }

    async def shutdown(self) -> None:
        """Shutdown external layer and release resources."""
        logger.info(
            "Shutting down External Layer...", extra={"event": LogEvent.SYSTEM_SHUTDOWN}
        )
        if self._email_service is not None and hasattr(self._email_service, "shutdown"):
            maybe_awaitable = self._email_service.shutdown()
            if inspect.isawaitable(maybe_awaitable):
                await maybe_awaitable
