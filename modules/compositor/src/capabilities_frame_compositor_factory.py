"""
Module: create_frame_compositor.py

Tujuan:
    Frame config → Frame-level compositor for single-frame rendering

Masalah:
    Per-frame composition needs isolated state to prevent frame-to-frame leakage

Solusi:
    Creates a frame-scoped compositor instance with clean state per frame
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._02_capabilities._03_compositor._09_compose.compositor_module import (
    FrameCompositor,
)
from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorDependencies,
    ImageProcessingPort,
    ViewportEntity,
    WorldEntity,
)


def create_frame_compositor(
    world: WorldEntity,
    viewport: ViewportEntity,
    image_processor: ImageProcessingPort | None = None,
    dependencies: CompositorDependencies | None = None,
) -> FrameCompositor:
    """Factory: Create raw FrameCompositor (backward compatible)."""
    if image_processor is None:
        from src.infrastructure._03_external._02_compositor.Adapter_Pillow_Image import (
            Adapter_Pillow_Image,
        )

        image_processor = Adapter_Pillow_Image()

    return FrameCompositor(
        world,
        viewport,
        image_processor=image_processor,
        dependencies=dependencies,
    )
