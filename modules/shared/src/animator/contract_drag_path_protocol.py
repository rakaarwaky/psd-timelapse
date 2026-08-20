"""
Purpose: Protocol for drag-path generation.
"""
from abc import ABC, abstractmethod
from modules.shared.src.animator.taxonomy_animator_vo import MotionKeyframeVO, DragKeyframeVO

class DragPathGeneratorProtocol(ABC):
    @staticmethod
    @abstractmethod
    def generate_drag_path(source_direction: str, start_frame: int, end_frame: int) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        ...
