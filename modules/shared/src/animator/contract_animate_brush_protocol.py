"""Contract for deterministic geometry-aware brush-path generation."""

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_vo import (
    BrushKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


class IAnimateBrushProtocol(ABC):
    """Generate brush reveal progress and motion data for one layer."""

    @staticmethod
    @abstractmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[BrushKeyframeVO]]:
        """Sweep along the layer's longest axis with monotonic pressure."""
        ...
