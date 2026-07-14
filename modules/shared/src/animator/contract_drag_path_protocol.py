# PURPOSE: Protocol for drag-path generation (capability contract layer).

from abc import ABC, abstractmethod

from ..common.taxonomy_base_vo import DragState
from ..common.taxonomy_common_vo import AnimationPath, AnimationProgress, Duration, Vector2
from ..scripting.taxonomy_scripting_narrative_vo import PathDirection
from ..scripting.taxonomy_scripting_psd_vo import CanvasHeightVO, CanvasWidthVO
from ..animator.taxonomy_animator_domain_vo import LayerAnimState
from ..animator.taxonomy_animator_vo import KwargsDictVO, RawStringVO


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
        eased_progress: AnimationProgress,
        raw_progress: AnimationProgress,
        viewport_width: CanvasWidthVO,
        viewport_height: CanvasHeightVO,
        direction: PathDirection = PathDirection.AUTO,
    ) -> None: ...

    @staticmethod
    @abstractmethod
    def generate_drag_path(
        target_position: Vector2,
        viewport_width: CanvasWidthVO,
        viewport_height: CanvasHeightVO,
        duration: Duration,
        direction: PathDirection = PathDirection.AUTO,
        **kwargs: KwargsDictVO,
    ) -> AnimationPath: ...

    @staticmethod
    @abstractmethod
    def resolve_drag_state(raw: RawStringVO) -> DragState: ...
