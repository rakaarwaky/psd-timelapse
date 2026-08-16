"""
Purpose: Coordinate space transformations between world, camera, and viewport.
"""

from typing import Protocol

from modules.shared.src.compositor.contract_coordinate_mapper_protocol import CoordinateMapperProtocol
from modules.shared.src.animator.taxonomy_animator_domain_vo import Rect
from modules.shared.src.common.taxonomy_common_vo import Vector2


class _CameraLike(Protocol):
    position: Vector2
    zoom_level: object

    def get_visible_rect(self, width: float, height: float) -> Rect: ...


class _ViewportLike(Protocol):
    dimensions: object


class CoordinateMapper(CoordinateMapperProtocol):
    """Maps between world, camera, and viewport coordinate spaces."""

    def __init__(self, camera: _CameraLike, viewport: _ViewportLike) -> None:
        self.camera = camera
        self.viewport = viewport

    # [Public] Core transforms
    def world_to_camera(self, world_pos: Vector2) -> Vector2:
        return world_pos.subtract(self.camera.position)

    def camera_to_world(self, camera_pos: Vector2) -> Vector2:
        return camera_pos.add(self.camera.position)

    def camera_to_viewport(self, camera_pos: Vector2) -> Vector2:
        scaled_x = camera_pos.x * self.camera.zoom_level
        scaled_y = camera_pos.y * self.camera.zoom_level
        return Vector2(
            scaled_x + float(self.viewport.dimensions.width) / 2,
            scaled_y + float(self.viewport.dimensions.height) / 2,
        )

    def viewport_to_camera(self, viewport_pos: Vector2) -> Vector2:
        centered_x = viewport_pos.x - float(self.viewport.dimensions.width) / 2
        centered_y = viewport_pos.y - float(self.viewport.dimensions.height) / 2
        return Vector2(centered_x / self.camera.zoom_level, centered_y / self.camera.zoom_level)

    def world_to_viewport(self, world_pos: Vector2) -> Vector2:
        camera_pos = self.world_to_camera(world_pos)
        return self.camera_to_viewport(camera_pos)

    def viewport_to_world(self, viewport_pos: Vector2) -> Vector2:
        camera_pos = self.viewport_to_camera(viewport_pos)
        return self.camera_to_world(camera_pos)

    def world_rect_to_viewport(self, world_rect: Rect) -> Rect:
        top_left = self.world_to_viewport(Vector2(world_rect.x, world_rect.y))
        return Rect(top_left.x, top_left.y, world_rect.width * self.camera.zoom_level, world_rect.height * self.camera.zoom_level)

    # [Helper] Visibility
    def is_visible(self, world_rect: Rect) -> bool:
        return world_rect.intersects(self.get_visible_world_rect())

    def get_visible_world_rect(self) -> Rect:
        return self.camera.get_visible_rect(
            float(self.viewport.dimensions.width), float(self.viewport.dimensions.height),
        )
