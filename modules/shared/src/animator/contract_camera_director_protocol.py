# PURPOSE: Protocol for camera direction

from abc import ABC, abstractmethod

from typing import List

from ..common.taxonomy_base_vo import CameraKeyframe, SemanticZoomIntent
from ..animator.taxonomy_animator_camera_entity import CameraEntity, CameraSequence
from ..animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    MotionBlurSystem,
)


class CameraDirectorProtocol(ABC):
    """Outbound port for camera direction and sequencing."""

    @staticmethod
    @abstractmethod
    def direct_camera_for_layers(
        layers: List[LayerEntity],
        layer_durations: List[int],
        canvas_width: int,
        canvas_height: int,
        transition_frames: int = 12,
    ) -> CameraSequence: ...

    @staticmethod
    @abstractmethod
    def build_camera_entity(
        kf: CameraKeyframe,
        canvas_width: int,
        canvas_height: int,
    ) -> CameraEntity: ...

    @staticmethod
    @abstractmethod
    def create_motion_blur_config(
        speed_px_per_frame: float,
        threshold: float = 5.0,
    ) -> MotionBlurSystem: ...

    @staticmethod
    @abstractmethod
    def compute_pan_speed(
        kf_from: CameraKeyframe,
        kf_to: CameraKeyframe,
    ) -> float: ...

    @staticmethod
    @abstractmethod
    def get_camera_module_description() -> str: ...

    @staticmethod
    @abstractmethod
    def camera_to_summary(state: CameraEntity) -> dict: ...

    @staticmethod
    @abstractmethod
    def get_camera_zoom(state: CameraEntity) -> float: ...

    @staticmethod
    @abstractmethod
    def is_camera_locked(state: CameraEntity) -> bool: ...

    @staticmethod
    @abstractmethod
    def is_camera_animating(state: CameraEntity) -> bool: ...

    @staticmethod
    @abstractmethod
    def resolve_zoom_intent(raw: str) -> SemanticZoomIntent: ...

    @staticmethod
    @abstractmethod
    def get_zoom_level(intent: SemanticZoomIntent) -> float: ...
