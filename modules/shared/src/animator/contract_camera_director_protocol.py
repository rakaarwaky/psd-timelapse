# PURPOSE: Protocol for camera direction

from abc import ABC, abstractmethod

from ..common.taxonomy_base_vo import CameraKeyframe, SemanticZoomIntent
from ..animator.taxonomy_animator_camera_entity import CameraEntity, CameraSequence
from ..animator.taxonomy_animator_camera_vo import WorldCoordinate, ZoomLevel
from ..animator.taxonomy_animator_camera_event import CameraMovedEvent, ZoomChangedEvent
from ..animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    MotionBlurSystem,
)
from ..common.taxonomy_common_vo import Duration, FrameCount, ScalarVO
from ..scripting.taxonomy_scripting_psd_vo import CanvasHeightVO, CanvasWidthVO
from .taxonomy_animator_vo import RawStringVO, SummaryDictVO


class CameraDirectorProtocol(ABC):
    """Outbound port for camera direction and sequencing."""

    @staticmethod
    @abstractmethod
    def direct_camera_for_layers(
        layers: list[LayerEntity],
        layer_durations: list[Duration],
        canvas_width: CanvasWidthVO,
        canvas_height: CanvasHeightVO,
        transition_frames: FrameCount,
    ) -> CameraSequence: ...

    @staticmethod
    @abstractmethod
    def build_camera_entity(
        kf: CameraKeyframe,
        canvas_width: CanvasWidthVO,
        canvas_height: CanvasHeightVO,
    ) -> CameraEntity: ...

    @staticmethod
    @abstractmethod
    def create_motion_blur_config(
        speed_px_per_frame: ScalarVO,
        threshold: ScalarVO,
    ) -> MotionBlurSystem: ...

    @staticmethod
    @abstractmethod
    def compute_pan_speed(
        kf_from: CameraKeyframe,
        kf_to: CameraKeyframe,
    ) -> ScalarVO: ...

    @staticmethod
    @abstractmethod
    def camera_to_summary(state: CameraEntity) -> SummaryDictVO: ...

    @staticmethod
    @abstractmethod
    def resolve_zoom_intent(raw: RawStringVO) -> SemanticZoomIntent: ...

    @staticmethod
    @abstractmethod
    def get_zoom_level(intent: SemanticZoomIntent) -> ScalarVO: ...
