"""Protocol for coordinate mapping capability."""

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_camera_vo import Vector2D
from ..animator.taxonomy_animator_domain_vo import Rect


class CoordinateMapperProtocol(ABC):
    """Maps between world, camera, and viewport coordinate spaces."""

    @abstractmethod
    def world_to_camera(self, world_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def camera_to_world(self, camera_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def camera_to_viewport(self, camera_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def viewport_to_camera(self, viewport_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def world_to_viewport(self, world_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def viewport_to_world(self, viewport_pos: Vector2D) -> Vector2D: ...

    @abstractmethod
    def world_rect_to_viewport(self, world_rect: Rect) -> Rect: ...

    @abstractmethod
    def is_visible(self, world_rect: Rect) -> bool: ...

    @abstractmethod
    def get_visible_world_rect(self) -> Rect: ...
