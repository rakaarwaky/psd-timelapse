"""
Module: lifecycle_manager.py

Tujuan:
    Manajer Lifecycle Bootstrap untuk integrasi dengan FastAPI.

Masalah:
    FastAPI memerlukan integrasi startup/shutdown event untuk mengelola lifecycle AppOrchestrator secara otomatis.

Solusi:
    BootstrapLifecycleManager bertindak sebagai jembatan antara event manager web server dan orkestrasi internal aplikasi.
"""
import logging
from typing import Optional
from src.bootstrap._00_foundation.app_orchestrator import AppOrchestrator
from src.bootstrap._01_development._03_interface.App_Producer import ProducerEngine
from src.core._02_capabilities._02_animator._03_generators.create_animator import (
    create_animator,
)
from src.core._02_capabilities._03_compositor._09_compose.create_frame_compositor import (
    create_frame_compositor,
)
from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Modeler import (
    AdapterPillowModeler,
)

logger = logging.getLogger(__name__)

class BootstrapLifecycleManager:
    """
    Manages the lifecycle of the Application Bootstrap.
    Acts as the bridge between FastAPI and the AppOrchestrator.
    """
    
    def __init__(self):
        self.orchestrator: Optional[AppOrchestrator] = None
        self.engine: Optional[ProducerEngine] = None

    async def startup(self):
        """Initialize the bootstrap sequence."""
        logger.info("🚀 Bootstrap Lifecycle: Startup Initiated")
        self.orchestrator = AppOrchestrator()
        await self.orchestrator.startup()
        
        # Initialize ProducerEngine (Legacy compatibility layer)
        if self.orchestrator.infra:
            self.engine = ProducerEngine(
                psd_port=self.orchestrator.infra.psd_reader,
                video_port=self.orchestrator.infra.video_port,
                gpu_renderer_port=self.orchestrator.infra.services.get("gpu_renderer"),
                ui_renderer_factory=lambda: AdapterPillowModeler(),
                animator_factory=create_animator,
                compositor_factory=lambda world, viewport: create_frame_compositor(
                    world, viewport
                ),
            )
        
        logger.info("✅ Bootstrap Lifecycle: Startup Complete")

    async def shutdown(self):
        """Terminate the bootstrap sequence."""
        logger.info("🛑 Bootstrap Lifecycle: Shutdown Initiated")
        if self.orchestrator:
            await self.orchestrator.shutdown()
        logger.info("👋 Bootstrap Lifecycle: Shutdown Complete")

# Global Instance
lifecycle_manager = BootstrapLifecycleManager()
