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
from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect
from modules.shared.src.common.taxonomy_common_vo import Vector2


# ── Individual transforms (inlined from separate files) ──────────────

def world_to_camera(world_pos: Vector2, camera_position: Vector2) -> Vector2:
    return world_pos.subtract(camera_position)


def camera_to_world(camera_pos: Vector2, camera_position: Vector2) -> Vector2:
    return camera_pos.add(camera_position)


def camera_to_viewport(
    camera_pos: Vector2, zoom: float, output_width: int, output_height: int,
) -> Vector2:
    scaled_x = camera_pos.x * zoom
    scaled_y = camera_pos.y * zoom
    return Vector2(scaled_x + output_width / 2, scaled_y + output_height / 2)


def viewport_to_camera(
    viewport_pos: Vector2, zoom: float, output_width: int, output_height: int,
) -> Vector2:
    centered_x = viewport_pos.x - output_width / 2
    centered_y = viewport_pos.y - output_height / 2
    return Vector2(centered_x / zoom, centered_y / zoom)


def world_to_viewport(
    world_pos: Vector2, camera_position: Vector2, zoom: float,
    output_width: int, output_height: int,
) -> Vector2:
    camera_pos = world_to_camera(world_pos, camera_position)
    return camera_to_viewport(camera_pos, zoom, output_width, output_height)


def viewport_to_world(
    viewport_pos: Vector2, camera_position: Vector2, zoom: float,
    output_width: int, output_height: int,
) -> Vector2:
    camera_pos = viewport_to_camera(viewport_pos, zoom, output_width, output_height)
    return camera_to_world(camera_pos, camera_position)


def world_rect_to_viewport(
    world_rect: Rect, camera_position: Vector2, zoom: float,
    output_width: int, output_height: int,
) -> Rect:
    top_left = world_to_viewport(
        Vector2(world_rect.x, world_rect.y), camera_position, zoom, output_width, output_height,
    )
    return Rect(top_left.x, top_left.y, world_rect.width * zoom, world_rect.height * zoom)


# ── CoordinateMapper ─────────────────────────────────────────────────

def _CoordinateMapper____init__(self, camera: CameraLike, viewport: ViewportLike):
    self.camera = camera
    self.viewport = viewport


def _CoordinateMapper__world_to_camera(self, world_pos: Vector2) -> Vector2:
    return world_to_camera(world_pos, self.camera.position)


def _CoordinateMapper__camera_to_world(self, camera_pos: Vector2) -> Vector2:
    return camera_to_world(camera_pos, self.camera.position)


def _CoordinateMapper__camera_to_viewport(self, camera_pos: Vector2) -> Vector2:
    return camera_to_viewport(
        camera_pos, self.camera.zoom_level,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__viewport_to_camera(self, viewport_pos: Vector2) -> Vector2:
    return viewport_to_camera(
        viewport_pos, self.camera.zoom_level,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__world_to_viewport(self, world_pos: Vector2) -> Vector2:
    return world_to_viewport(
        world_pos, self.camera.position, self.camera.zoom_level,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__viewport_to_world(self, viewport_pos: Vector2) -> Vector2:
    return viewport_to_world(
        viewport_pos, self.camera.position, self.camera.zoom_level,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__world_rect_to_viewport(self, world_rect: Rect) -> Rect:
    return world_rect_to_viewport(
        world_rect, self.camera.position, self.camera.zoom_level,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def _CoordinateMapper__is_visible(self, world_rect: Rect) -> bool:
    return is_visible_worker(world_rect, self.get_visible_world_rect())


def _CoordinateMapper__get_visible_world_rect(self) -> Rect:
    return get_visible_world_rect_worker(
        self.camera.get_visible_rect,
        float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
    )


def CoordinateMapper(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CoordinateMapper`."""
    _obj = SimpleNamespace(_capability_name="CoordinateMapper")
    setattr(_obj, "world_to_camera", MethodType(_CoordinateMapper__world_to_camera, _obj))
    setattr(_obj, "camera_to_world", MethodType(_CoordinateMapper__camera_to_world, _obj))
    setattr(_obj, "camera_to_viewport", MethodType(_CoordinateMapper__camera_to_viewport, _obj))
    setattr(_obj, "viewport_to_camera", MethodType(_CoordinateMapper__viewport_to_camera, _obj))
    setattr(_obj, "world_to_viewport", MethodType(_CoordinateMapper__world_to_viewport, _obj))
    setattr(_obj, "viewport_to_world", MethodType(_CoordinateMapper__viewport_to_world, _obj))
    setattr(_obj, "world_rect_to_viewport", MethodType(_CoordinateMapper__world_rect_to_viewport, _obj))
    setattr(_obj, "is_visible", MethodType(_CoordinateMapper__is_visible, _obj))
    setattr(_obj, "get_visible_world_rect", MethodType(_CoordinateMapper__get_visible_world_rect, _obj))
    _CoordinateMapper____init__(_obj, *args, **kwargs)
    return _obj
