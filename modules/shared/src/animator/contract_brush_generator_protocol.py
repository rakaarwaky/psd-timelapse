# PURPOSE: Protocol for brush generator capabilities.

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    BrushPathType,
    BrushTool,
    LayerEntity,
    Rect,
)
from ..animator.taxonomy_animator_entity import RevealMaskEntity
from ..animator.taxonomy_animator_error import AnimationErrorCategory
from ..animator.taxonomy_animator_event import BrushStrokeAnimatedEvent
from ..animator.taxonomy_animator_vo import (
    BrushSize,
    EntityRefVO,
    ProcessorRefVO,
    RawStringVO,
    SizeTupleVO,
)
from ..common.taxonomy_common_vo import (
    AnimationPath,
    AnimationProgress,
    ScalarVO,
    Vector2,
)


class BrushGeneratorProtocol(ABC):
    """Protocol for brush generator capabilities."""

    @staticmethod
    @abstractmethod
    def select_path_type(raw: RawStringVO) -> BrushPathType: ...

    @staticmethod
    @abstractmethod
    def create_brush_tool_for_layer(layer_bounds: Rect, hardness: ScalarVO = ScalarVO(0.3)) -> BrushTool: ...

    @staticmethod
    @abstractmethod
    def generate_reveal_mask(
        layer_size: SizeTupleVO,
        path: AnimationPath,
        progress: AnimationProgress,
        brush_size: BrushSize,
        blur_radius: ScalarVO,
        layer_origin: Vector2 | None = None,
        image_processor: ProcessorRefVO = ProcessorRefVO(),
    ) -> EntityRefVO: ...

    @staticmethod
    @abstractmethod
    def apply_mask_to_layer(
        layer_image: LayerEntity, mask: RevealMaskEntity, image_processor: ProcessorRefVO
    ) -> EntityRefVO: ...
