"""
Module: create_compositor.py

Tujuan:
    Port implementations → Configured compositor instance

Masalah:
    Compositor depends on multiple ports that must be wired correctly

Solusi:
    Creates compositor with injected port dependencies (ImageLibrary, ArrayMath, Renderer)
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorDependencies,
    CompositorConfig,
    ImageProcessingPort,
    ViewportEntity,
    WorldEntity,
)
from src.core._02_capabilities._03_compositor._09_compose.frame_coordinator import (
    CompositorOrchestrator,
)


def create_compositor(  # type: ignore[no-untyped-def]
    world: WorldEntity,
    viewport: ViewportEntity,
    image_processor: ImageProcessingPort | None = None,
    dependencies: CompositorDependencies | None = None,
    **config_kwargs,
) -> CompositorOrchestrator:
    """Factory: Create compositor orchestrator with configuration."""
    config = CompositorConfig(**config_kwargs)
    return CompositorOrchestrator(
        world,
        viewport,
        config,
        image_processor=image_processor,
        dependencies=dependencies,
    )
