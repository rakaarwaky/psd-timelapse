# PURPOSE: Protocol for brush generator capabilities.

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    BrushPathType,
    BrushTool,
    LayerEntity,
    Pressure,
    Rect,
)
from ..animator.taxonomy_animator_entity import RevealMaskEntity
from ..common.taxonomy_common_vo import (
    AnimationPath,
    Rect2D,
    Vector2,
)


class BrushGeneratorProtocol(ABC):
    """Protocol for brush generator capabilities."""

    @staticmethod
    @abstractmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: int = 3,
        duration: float = 1.5,
        brush_size: float = 0.0,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def select_path_type(raw: str) -> BrushPathType: ...

    @staticmethod
    @abstractmethod
    def needs_control_points(path_type: BrushPathType) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_curve_path(path_type: BrushPathType) -> bool: ...

    @staticmethod
    @abstractmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: float = 0.0) -> float: ...

    @staticmethod
    @abstractmethod
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: float = 0.3) -> BrushTool: ...

    @staticmethod
    @abstractmethod
    def generate_reveal_mask(
        layer_size: tuple[int, int],
        path: AnimationPath,
        progress: float,
        brush_size: float,
        blur_radius: float = 15.0,
        layer_origin: Vector2 | None = None,
        image_processor: object = None,
    ) -> object: ...

    @staticmethod
    @abstractmethod
    def generate_reveal_mask_v2(
        layer_size: tuple[int, int],
        path: AnimationPath,
        progress: float,
        tool: BrushTool,
        layer_origin: Vector2 | None = None,
        image_processor: object = None,
    ) -> object: ...

    @staticmethod
    @abstractmethod
    def apply_mask_to_layer(
        layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: object
    ) -> object: ...

    @staticmethod
    @abstractmethod
    def interpolate_brush_size(
        pressure: Pressure,
        min_size: float = 1.0,
        max_size: float = 50.0,
    ) -> float: ...

    @staticmethod
    @abstractmethod
    def apply_pressure_curve(
        pressure: Pressure,
        gamma: float = 1.5,
    ) -> float: ...

    @staticmethod
    @abstractmethod
    def create_pressure_from_raw(raw: float) -> Pressure: ...
