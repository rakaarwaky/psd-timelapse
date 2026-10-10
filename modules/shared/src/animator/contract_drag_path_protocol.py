"""Contract for deterministic geometry-aware drag-path generation."""

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_vo import (
    DragKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D


class IDragPathGeneratorProtocol(ABC):
    """Generate motion and drag keyframes for one animated layer."""

    @staticmethod
    @abstractmethod
    def generate_drag_path(
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        """Move from the selected source edge to the PSD-native target bounds."""
        ...
