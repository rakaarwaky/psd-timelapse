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

from modules.shared.src.compositor.contract_camera_viewport_port import (
    CameraLike,
    ViewportLike,
)

from modules.shared.src.compositor.contract_visibility import VisibilityChecker
from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect
from modules.shared.src.common.taxonomy_common_vo import Vector2


class CoordinateTransforms:
    """Pure math coordinate transforms (stateless, static methods)."""

    # [Utility]
    @staticmethod
    def world_to_camera(world_pos: Vector2, camera_position: Vector2) -> Vector2:
        return world_pos.subtract(camera_position)

    # [Utility]
    @staticmethod
    def camera_to_world(camera_pos: Vector2, camera_position: Vector2) -> Vector2:
        return camera_pos.add(camera_position)

    # [Utility]
    @staticmethod
    def camera_to_viewport(
        camera_pos: Vector2, zoom: float, output_width: int, output_height: int,
    ) -> Vector2:
        scaled_x = camera_pos.x * zoom
        scaled_y = camera_pos.y * zoom
        return Vector2(scaled_x + output_width / 2, scaled_y + output_height / 2)

    # [Utility]
    @staticmethod
    def viewport_to_camera(
        viewport_pos: Vector2, zoom: float, output_width: int, output_height: int,
    ) -> Vector2:
        centered_x = viewport_pos.x - output_width / 2
        centered_y = viewport_pos.y - output_height / 2
        return Vector2(centered_x / zoom, centered_y / zoom)

    # [Utility]
    @staticmethod
    def world_to_viewport(
        world_pos: Vector2, camera_position: Vector2, zoom: float,
        output_width: int, output_height: int,
    ) -> Vector2:
        camera_pos = CoordinateTransforms.world_to_camera(world_pos, camera_position)
        return CoordinateTransforms.camera_to_viewport(camera_pos, zoom, output_width, output_height)

    # [Utility]
    @staticmethod
    def viewport_to_world(
        viewport_pos: Vector2, camera_position: Vector2, zoom: float,
        output_width: int, output_height: int,
    ) -> Vector2:
        camera_pos = CoordinateTransforms.viewport_to_camera(viewport_pos, zoom, output_width, output_height)
        return CoordinateTransforms.camera_to_world(camera_pos, camera_position)

    # [Utility]
    @staticmethod
    def world_rect_to_viewport(
        world_rect: Rect, camera_position: Vector2, zoom: float,
        output_width: int, output_height: int,
    ) -> Rect:
        top_left = CoordinateTransforms.world_to_viewport(
            Vector2(world_rect.x, world_rect.y), camera_position, zoom, output_width, output_height,
        )
        return Rect(top_left.x, top_left.y, world_rect.width * zoom, world_rect.height * zoom)


class CoordinateMapper:
    """Stateful coordinate mapper bound to a camera and viewport."""

    def __init__(self, camera: CameraLike, viewport: ViewportLike) -> None:
        self.camera = camera
        self.viewport = viewport

    # [Utility]
    def world_to_camera(self, world_pos: Vector2) -> Vector2:
        return CoordinateTransforms.world_to_camera(world_pos, self.camera.position)

    # [Utility]
    def camera_to_world(self, camera_pos: Vector2) -> Vector2:
        return CoordinateTransforms.camera_to_world(camera_pos, self.camera.position)

    # [Utility]
    def camera_to_viewport(self, camera_pos: Vector2) -> Vector2:
        return CoordinateTransforms.camera_to_viewport(
            camera_pos, self.camera.zoom_level,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )

    # [Utility]
    def viewport_to_camera(self, viewport_pos: Vector2) -> Vector2:
        return CoordinateTransforms.viewport_to_camera(
            viewport_pos, self.camera.zoom_level,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )

    # [Utility]
    def world_to_viewport(self, world_pos: Vector2) -> Vector2:
        return CoordinateTransforms.world_to_viewport(
            world_pos, self.camera.position, self.camera.zoom_level,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )

    # [Utility]
    def viewport_to_world(self, viewport_pos: Vector2) -> Vector2:
        return CoordinateTransforms.viewport_to_world(
            viewport_pos, self.camera.position, self.camera.zoom_level,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )

    # [Utility]
    def world_rect_to_viewport(self, world_rect: Rect) -> Rect:
        return CoordinateTransforms.world_rect_to_viewport(
            world_rect, self.camera.position, self.camera.zoom_level,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )

    # [Utility]
    def is_visible(self, world_rect: Rect) -> bool:
        return VisibilityChecker.is_visible(world_rect, self.get_visible_world_rect())

    # [Utility]
    def get_visible_world_rect(self) -> Rect:
        return VisibilityChecker.get_visible_world_rect(
            self.camera.get_visible_rect,
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )


# ── VisibilityChecker (merged from capabilities_visibility) ──────────────

from typing import Any as _Any


class VisibilityChecker:
    """Visibility and bounds calculation utilities."""

    # [Utility]
    @staticmethod
    def get_visible_world_rect(
        camera_get_visible_rect: _Any,
        output_width: int,
        output_height: int,
    ) -> Rect:
        """Get the world-space rectangle currently visible."""
        return camera_get_visible_rect(output_width, output_height)  # type: ignore[no-any-return]

    # [Utility]
    @staticmethod
    def is_visible(world_rect: Rect, visible_world_rect: Rect) -> bool:
        """Check if a world-space rectangle is visible in the viewport."""
        return world_rect.intersects(visible_world_rect)
