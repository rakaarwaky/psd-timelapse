"""
Module: Factory_Compositor.py

Tujuan:
    Factory untuk pembuatan instance Compositor.

Masalah:
    Instansiasi engine komposisi gambar memerlukan konfigurasi viewport dan world state yang spesifik.

Solusi:
    Menyediakan interface factory untuk menghasilkan objek compositor yang siap pakai.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from src.core._01_taxonomy._01_value_objects._10_config.compositor_config import (
    CompositorConfig,
)
from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_dependencies import (
    CompositorDependencies,
)
from src.core._02_capabilities._03_compositor._09_compose import (
    CompositorOrchestrator,
    FrameCompositor,
    MultiLayerCompositor,
    create_compositor,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        ImageProcessingPort,
        ViewportEntity,
        WorldEntity,
    )


@dataclass
class CompositorBundle:
    """Bundle containing all compositor instances."""

    orchestrator: CompositorOrchestrator
    frame_compositor: FrameCompositor
    config: CompositorConfig
    dependencies: CompositorDependencies = field(default_factory=CompositorDependencies)


class CompositorFactory:
    """Factory untuk merakit CompositorOrchestrator dengan semua dependensinya."""

    def create(
        self,
        world: WorldEntity,
        viewport: ViewportEntity,
        config: dict[str, Any] | None = None,
        image_processor: ImageProcessingPort | None = None,
    ) -> CompositorOrchestrator:
        """
        Create a CompositorOrchestrator with configuration.

        Args:
            world: WorldEntity dengan document dan canvas info
            viewport: ViewportEntity untuk output dimensions
            config: Optional config dictionary
            image_processor: Optional image processing port

        Returns:
            Configured CompositorOrchestrator instance.
        """
        print("[CompositorFactory] Merakit CompositorOrchestrator...")

        config = config or {}
        dependencies = self._create_dependencies(config)

        orchestrator = create_compositor(
            world=world,
            viewport=viewport,
            image_processor=image_processor,
            dependencies=dependencies,
            **config,
        )

        print("[CompositorFactory] CompositorOrchestrator selesai dirakit")
        return orchestrator

    def create_bundle(
        self,
        world: WorldEntity,
        viewport: ViewportEntity,
        config: dict[str, Any] | None = None,
        image_processor: ImageProcessingPort | None = None,
    ) -> CompositorBundle:
        """
        Create a complete CompositorBundle with all components.

        Args:
            world: WorldEntity dengan document dan canvas info
            viewport: ViewportEntity untuk output dimensions
            config: Optional config dictionary
            image_processor: Optional image processing port

        Returns:
            CompositorBundle containing orchestrator and frame compositor.
        """
        print("[CompositorFactory] Merakit CompositorBundle...")

        config_dict = config or {}
        dependencies = self._create_dependencies(config_dict)
        compositor_config = CompositorConfig(**config_dict)

        orchestrator = create_compositor(
            world=world,
            viewport=viewport,
            image_processor=image_processor,
            dependencies=dependencies,
        )

        bundle = CompositorBundle(
            orchestrator=orchestrator,
            frame_compositor=orchestrator.compositor,
            config=compositor_config,
            dependencies=dependencies,
        )

        print("[CompositorFactory] CompositorBundle selesai dirakit")
        return bundle

    def create_multi_layer_compositor(
        self,
        width: int,
        height: int,
        background_color: tuple[Any, ...] = (0, 0, 0, 0),
    ) -> MultiLayerCompositor:
        """
        Create a MultiLayerCompositor for static/dynamic layer separation.

        Args:
            width: Canvas width
            height: Canvas height
            background_color: Background color tuple (RGBA)

        Returns:
            MultiLayerCompositor instance.
        """
        print("[CompositorFactory] Merakit MultiLayerCompositor...")
        return MultiLayerCompositor(
            width=width,
            height=height,
            background_color=background_color,
        )

    def _create_dependencies(
        self,
        config: dict[str, Any],
    ) -> CompositorDependencies:
        """Create compositor dependencies from config."""
        # Default: empty dependencies (lazy loaded by orchestrator)
        return CompositorDependencies()

    def _check_gpu_available(self) -> bool:
        """Check if GPU compositing is available."""
        try:
            import cupy  # type: ignore[import-untyped]  # noqa: F401

            return True
        except ImportError:
            return False
