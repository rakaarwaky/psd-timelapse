"""
Module: src/bootstrap/_01_development/_01_wiring/Wire_Compositor.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._01_taxonomy._01_value_objects._12_compositor.compositor_dependencies import (
    CompositorDependencies,
)
from src.core._02_capabilities._03_compositor._09_compose import (
    CompositorOrchestrator,
    FrameCompositor,
    create_compositor,
    create_frame_compositor,
)
from src.core._02_capabilities._05_system._06_mappers.coordinate_mapper import (
    CoordinateMapper,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        ImageProcessingPort,
        ViewportEntity,
        WorldEntity,
    )
    from src.core._02_capabilities._05_system._06_mappers.camera_like import (
        CameraLike,
    )
    from src.core._02_capabilities._05_system._06_mappers.viewport_like import (
        ViewportLike,
    )


def wire_compositor_orchestrator(
    world: WorldEntity,
    viewport: ViewportEntity,
    image_processor: ImageProcessingPort | None = None,
    dependencies: CompositorDependencies | None = None,
    **config_kwargs,
) -> CompositorOrchestrator:
    """
    Wire compositor orchestrator with all dependencies.

    This is the primary entry point for creating a fully-wired
    CompositorOrchestrator in the bootstrap layer.

    Args:
        world: WorldEntity containing document and canvas info
        viewport: ViewportEntity for output dimensions
        image_processor: Optional image processing port
        dependencies: Optional compositor dependencies
        **config_kwargs: Additional config options

    Returns:
        Fully wired CompositorOrchestrator instance.

    Example:
        orchestrator = wire_compositor_orchestrator(
            world=world_entity,
            viewport=viewport_entity,
        )
        frame = orchestrator.compose_frame(layer_states, find_layer_fn)
    """
    return create_compositor(
        world=world,
        viewport=viewport,
        image_processor=image_processor,
        dependencies=dependencies,
        **config_kwargs,
    )


def wire_frame_compositor(
    world: WorldEntity,
    viewport: ViewportEntity,
    image_processor: ImageProcessingPort | None = None,
    dependencies: CompositorDependencies | None = None,
) -> FrameCompositor:
    """
    Wire raw FrameCompositor (backward compatible).

    Use this when you need direct access to compose methods
    without the orchestrator wrapper.

    Args:
        world: WorldEntity containing document and canvas info
        viewport: ViewportEntity for output dimensions
        image_processor: Optional image processing port
        dependencies: Optional compositor dependencies

    Returns:
        FrameCompositor instance.
    """
    return create_frame_compositor(
        world=world,
        viewport=viewport,
        image_processor=image_processor,
        dependencies=dependencies,
    )


def wire_coordinate_mapper(
    camera: CameraLike,
    viewport: ViewportLike,
) -> CoordinateMapper:
    """
    Wire CoordinateMapper for coordinate transformations.

    Args:
        camera: CameraLike protocol for camera position/zoom
        viewport: ViewportLike protocol for output dimensions

    Returns:
        CoordinateMapper instance.
    """
    return CoordinateMapper(camera=camera, viewport=viewport)
