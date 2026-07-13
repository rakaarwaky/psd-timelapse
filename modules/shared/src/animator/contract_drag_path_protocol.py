# PURPOSE: Protocol mirroring DragProcessor (all methods, public + helpers).

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerAnimState
from modules.shared.src.common.taxonomy_base_vo import DragState
from modules.shared.src.common.taxonomy_common_vo import AnimationPath, Vector2


class DragPathGeneratorProtocol(ABC):
    """Contract protocol for DragProcessor; every capability method has a matching abstract method."""

    @staticmethod
    @abstractmethod
    def animate_drag(state: LayerAnimState, target_pos: Vector2, eased_progress: float, raw_progress: float, viewport_width: int, viewport_height: int, direction: str) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_drag_path(target_position: Vector2, viewport_width: int, viewport_height: int, direction: str, duration: float, **kwargs: object) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def resolve_drag_state(raw: str) -> DragState: ...

    @staticmethod
    @abstractmethod
    def is_dragging(state: DragState) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_idle(state: DragState) -> bool: ...
