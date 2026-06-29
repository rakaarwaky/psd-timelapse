"""
Module: create_coordinate_mapper.py

Tujuan:
    Camera + Viewport config → Configured CoordinateMapper instance

Masalah:
    CoordinateMapper needs proper setup with current camera and viewport state

Solusi:
    Factory that creates a CoordinateMapper with the current camera position, zoom, and viewport resolution
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core._02_capabilities._05_system._06_mappers.coordinate_mapper import (
        CoordinateMapper,
    )

    from ..system_protocol import (
        CameraEntity,
        ViewportEntity,
        WorldEntity,
    )


def create_coordinate_mapper(
    camera: CameraEntity,
    viewport: ViewportEntity,
) -> CoordinateMapper:
    """
    Factory: Create CoordinateMapper with camera and viewport.

    Args:
        camera: Camera entity for position/zoom
        viewport: Viewport entity for output dimensions

    Returns:
        Configured CoordinateMapper instance
    """
    from src.core._02_capabilities._05_system._06_mappers.coordinate_mapper import (
        CoordinateMapper,  # noqa: PLC0415
    )

    return CoordinateMapper(camera=camera, viewport=viewport)  # type: ignore[unused-ignore]


def create_for_world(
    world: WorldEntity,
    viewport: ViewportEntity,
    zoom: float = 1.0,
) -> CoordinateMapper:
    """
    Factory: Auto-configure CoordinateMapper for a specific World.

    Automatically centers the camera on the World's dimensions.

    Args:
        world: WorldEntity containing dimensions (width/height).
        viewport: ViewportEntity for output.
        zoom: Initial zoom level (default: 1.0).

    Returns:
        CoordinateMapper with Camera centered on the World.
    """
    from ..system_protocol import (
        CameraEntity,
        Vector2,
    )  # noqa: PLC0415

    # Calculate Center of the World
    center_x = world.width / 2.0
    center_y = world.height / 2.0

    camera = CameraEntity(
        position=Vector2(center_x, center_y),
        zoom_level=zoom,
    )

    return create_coordinate_mapper(camera, viewport)


def create_auto_fit_mapper(
    world: WorldEntity,
    viewport: ViewportEntity,
    padding: float = 0.1,
) -> CoordinateMapper:
    """
    Factory: Create a CoordinateMapper that auto-fits all visible content.

    Calculates the aggregate bounds of all visible layers and adjusts
    the camera position and zoom level to fit them within the viewport.

    Args:
        world: WorldEntity containing layers.
        viewport: ViewportEntity for output resolution.
        padding: Percentage of padding to add around content (default: 0.1 = 10%).

    Returns:
        CoordinateMapper configured to fit all visible content.
    """
    from ..system_protocol import (
        CameraEntity,
        Vector2,
    )
    from .calculate_content_bounds import calculate_content_bounds

    # 1. Calculate Content Bounds
    bounds = calculate_content_bounds(world)

    if bounds is None:
        # Fallback to canvas centering if no layers are visible
        return create_for_world(world, viewport)

    # 2. Calculate Center
    center = bounds.center()

    # 3. Calculate Optimal Zoom
    # Target dimensions include padding
    target_width = bounds.width * (1.0 + padding * 2.0)
    target_height = bounds.height * (1.0 + padding * 2.0)

    # Viewport dimensions
    vp_width = float(viewport.dimensions.width)
    vp_height = float(viewport.dimensions.height)

    # Scale factors for both axes
    zoom_x = vp_width / target_width if target_width > 0 else 1.0
    zoom_y = vp_height / target_height if target_height > 0 else 1.0

    # Minimum zoom to fit both axes
    optimal_zoom = min(zoom_x, zoom_y)

    # 4. Create Camera & Mapper
    camera = CameraEntity(
        position=Vector2(center.x, center.y),
        zoom_level=optimal_zoom,
    )

    return create_coordinate_mapper(camera, viewport)
