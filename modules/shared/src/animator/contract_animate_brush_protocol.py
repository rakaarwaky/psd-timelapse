# PURPOSE: Protocol for brush animation execution

from abc import ABC, abstractmethod

from ..animator.taxonomy_animator_domain_vo import (
    BrushTool,
    LayerAnimState,
)
from ..animator.taxonomy_animator_vo import (
    ActionRefVO,
    BrushSize,
    EntityRefVO,
    ProcessorRefVO,
    SummaryDictVO,
)
from ..common.taxonomy_common_vo import (
    AnimationPath,
    AnimationProgress,
    CountVO,
    Duration,
    EasingCurve,
    Rect2D,
)


class AnimateBrushProtocol(ABC):
    """Outbound port for brush animation execution."""

    @abstractmethod
    def __call__(self, state: LayerAnimState, progress: AnimationProgress) -> None: ...

    @staticmethod
    @abstractmethod
    def animate_brush(
        state: LayerAnimState,
        progress: AnimationProgress,
        brush_tool: BrushTool | None = None,
        easing: EasingCurve | None = None,
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        complexity: CountVO,
        duration: Duration,
        brush_size: BrushSize,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def calculate_brush_size(layer_bounds: Rect2D, override_size: BrushSize) -> BrushSize: ...

    @staticmethod
    @abstractmethod
    def update_brush_action(
        state: LayerAnimState,
        action: ActionRefVO,
        progress: AnimationProgress,
        animate_brush_fn: ProcessorRefVO,
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def brush_entity_to_summary(entity: EntityRefVO) -> SummaryDictVO: ...
