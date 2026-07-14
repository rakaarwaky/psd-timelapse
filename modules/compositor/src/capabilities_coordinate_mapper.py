"""
Module: coordinate_mapper.py

Tujuan:
    Any coordinate space → Any other coordinate space

Masalah:
    Bidirectional mapping between World, Camera, and Viewport spaces

Solusi:
    Unified coordinate mapper supporting all 6 directional transformations
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace

from src.core._01_taxonomy._05_contracts._01_ports.graphics.camera_like import CameraLike
from src.core._01_taxonomy._05_contracts._01_ports.graphics.viewport_like import ViewportLike

from .capabilities_visibility import (
    get_visible_world_rect as get_visible_world_rect_worker,
)
from .capabilities_visibility import is_visible as is_visible_worker
from .contract_compositor_protocol import (
    Rect,
    Vector2,
)
from .capabilities_camera_to_viewport import camera_to_viewport
from .capabilities_camera_to_world import camera_to_world
from .capabilities_viewport_to_camera import viewport_to_camera
from .capabilities_viewport_to_world import viewport_to_world
from .capabilities_world_rect_to_viewport import world_rect_to_viewport
from .capabilities_world_to_camera import world_to_camera
from .capabilities_world_to_viewport import world_to_viewport


def _CoordinateMapper____init__(self, camera: CameraLike, viewport: ViewportLike):
    self.camera = camera
    self.viewport = viewport


def _CoordinateMapper__world_to_camera(self, world_pos: Vector2) -> Vector2:
    """Convert world coordinates to camera-relative coordinates."""
    return world_to_camera(world_pos, self.camera.position)


def _CoordinateMapper__camera_to_world(self, camera_pos: Vector2) -> Vector2:
    """Convert camera-relative coordinates back to world space."""
    return camera_to_world(camera_pos, self.camera.position)


def _CoordinateMapper__camera_to_viewport(self, camera_pos: Vector2) -> Vector2:
    """Convert camera-relative position to viewport pixel coordinates."""
    return camera_to_viewport(
        camera_pos,
        self.camera.zoom_level,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__viewport_to_camera(self, viewport_pos: Vector2) -> Vector2:
    """Convert viewport pixel position back to camera space."""
    return viewport_to_camera(
        viewport_pos,
        self.camera.zoom_level,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__world_to_viewport(self, world_pos: Vector2) -> Vector2:
    """Direct conversion from world space to viewport pixels."""
    return world_to_viewport(
        world_pos,
        self.camera.position,
        self.camera.zoom_level,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__viewport_to_world(self, viewport_pos: Vector2) -> Vector2:
    """Direct conversion from viewport pixels to world space."""
    return viewport_to_world(
        viewport_pos,
        self.camera.position,
        self.camera.zoom_level,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__world_rect_to_viewport(self, world_rect: Rect) -> Rect:
    """Transform a world-space rectangle to viewport space."""
    return world_rect_to_viewport(
        world_rect,
        self.camera.position,
        self.camera.zoom_level,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__is_visible(self, world_rect: Rect) -> bool:
    """Check if a world-space rectangle is visible in the viewport."""
    visible_world_rect = self.get_visible_world_rect()
    return is_visible_worker(world_rect, visible_world_rect)


def _CoordinateMapper__get_visible_world_rect(self) -> Rect:
    """Get the world-space rectangle currently visible."""
    return get_visible_world_rect_worker(
        self.camera.get_visible_rect,
        float(self.viewport.dimensions.width),
        float(self.viewport.dimensions.height),
    )


def CoordinateMapper(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CoordinateMapper`."""
    _obj = SimpleNamespace(_capability_name="CoordinateMapper")
    setattr(
        _obj, "world_to_camera", MethodType(_CoordinateMapper__world_to_camera, _obj)
    )
    setattr(
        _obj, "camera_to_world", MethodType(_CoordinateMapper__camera_to_world, _obj)
    )
    setattr(
        _obj,
        "camera_to_viewport",
        MethodType(_CoordinateMapper__camera_to_viewport, _obj),
    )
    setattr(
        _obj,
        "viewport_to_camera",
        MethodType(_CoordinateMapper__viewport_to_camera, _obj),
    )
    setattr(
        _obj,
        "world_to_viewport",
        MethodType(_CoordinateMapper__world_to_viewport, _obj),
    )
    setattr(
        _obj,
        "viewport_to_world",
        MethodType(_CoordinateMapper__viewport_to_world, _obj),
    )
    setattr(
        _obj,
        "world_rect_to_viewport",
        MethodType(_CoordinateMapper__world_rect_to_viewport, _obj),
    )
    setattr(_obj, "is_visible", MethodType(_CoordinateMapper__is_visible, _obj))
    setattr(
        _obj,
        "get_visible_world_rect",
        MethodType(_CoordinateMapper__get_visible_world_rect, _obj),
    )
    _CoordinateMapper____init__(_obj, *args, **kwargs)
    return _obj
