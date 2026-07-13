# PURPOSE: Protocol for drag-path generation (capability contract layer).

from abc import ABC, abstractmethod

from ..common.taxonomy_base_vo import DragState
from ..common.taxonomy_common_vo import AnimationPath, Vector2
from ..animator.taxonomy_animator_domain_vo import LayerAnimState


class DragPathGeneratorProtocol(ABC):
    """Protocol implemented by the drag-path capability.

    Decouples ``AnimationPathCreator`` (which orchestrates path creation)
    from the concrete ``DragPathGenerator`` capability, satisfying AES201
    (no capability->capability import).
    """

    @staticmethod
    @abstractmethod
    def animate_drag(
        state: LayerAnimState,
        target_pos: Vector2,
        eased_progress: float,
        raw_progress: float,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: int,
        viewport_height: int,
        direction: str = "auto",
        duration: float = 0.8,
        **kwargs: object,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def resolve_drag_state(raw: str) -> DragState: ...

    @staticmethod
    @abstractmethod
    def is_dragging(state: DragState) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_idle(state: DragState) -> bool: ...
