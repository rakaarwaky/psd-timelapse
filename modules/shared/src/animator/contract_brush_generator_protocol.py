# PURPOSE: Protocol for brush generator capabilities.

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    BrushPathType,
    BrushTool,
    LayerEntity,
    Rect,
)
from ..animator.taxonomy_animator_entity import RevealMaskEntity
from ..common.taxonomy_common_vo import (
    AnimationPath,
    Vector2,
)


class BrushGeneratorProtocol(ABC):
    """Protocol for brush generator capabilities."""

    @staticmethod
    @abstractmethod
    def select_path_type(raw: str) -> BrushPathType: ...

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
