"""
Module: Wiring_Production.py

Tujuan:
    Konfigurasi wiring khusus untuk lingkungan Produksi.

Masalah:
    Lingkungan produksi memerlukan adapter infrastruktur yang real (seperti S3 dan PostgreSQL) sebagai lawan dari mock/memory.

Solusi:
    Menghubungkan port domain ke adapter infrastruktur produksi yang sebenarnya.
"""

from typing import Optional

from src.bootstrap._00_foundation.capability_wiring import CapabilityDependencies
from src.bootstrap._00_foundation.infra_initializer import InfrastructureContainer
from src.bootstrap._02_production._00_wiring.Wiring_Health import HealthWiring


class ProductionWiring:
    """
    Production bootstrap wiring without mocks.

    Uses real infrastructure adapters and services instead of development mocks.
    """

    def __init__(self, infra: InfrastructureContainer):
        """
        Initialize production wiring.

        Args:
            infra: Initialized infrastructure container with all real services
        """
        self.infra = infra

        # 1. Capability Dependencies (The Workforce)
        # Menteri Tenaga Kerja untuk bootstrap - connects capabilities to infrastructure
        self.capability_deps = CapabilityDependencies(infra)

        # 2. Health Check & Monitoring
        # Monitor system health and collect metrics
        self.health = HealthWiring(infra)

    def get_director_engine_dependencies(self):
        """
        Get all dependencies needed for DirectorEngine.

        Returns:
            Dict with all factories and adapters for DirectorEngine
        """
        return {
            # Timing
            "create_timeline_fn": self.capability_deps.create_timeline_fn,
            # Rendering
            "execute_cpu_render_fn": self.capability_deps.execute_cpu_render_fn,
            "execute_gpu_render_fn": self.capability_deps.execute_gpu_render_fn,
            # Animation
            "animator_factory": self.capability_deps.animator_factory,
            "compositor_factory": self.capability_deps.compositor_factory,
            # Infrastructure Adapters (Direct from infra)
            "cpu_backend": self.capability_deps.cpu_backend,
            "gpu_backend": self.capability_deps.gpu_backend,
            "layer_compositor_adapter": self.capability_deps.layer_compositor_adapter,
            # Additional
            "cursor_overlay_adapter": self.capability_deps.cursor_overlay_adapter,
        }


def wire_production_container(
    infra: InfrastructureContainer, container: Optional[object] = None
) -> ProductionWiring:
    """
    Wire up DI container with production-specific implementations.

    Args:
        infra: Initialized infrastructure container
        container: Optional container instance (not used, for compatibility)

    Returns:
        ProductionWiring instance with all production wiring
    """
    return ProductionWiring(infra)


__all__ = [
    "ProductionWiring",
    "wire_production_container",
]
