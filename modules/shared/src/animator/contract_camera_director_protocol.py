# PURPOSE: Protocol mirroring CameraDirector (all methods, public + helpers).

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity, CameraSequence
from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity, MotionBlurSystem
from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe, SemanticZoomIntent
from typing import List


class CameraDirectorProtocol(ABC):
    """Contract protocol for CameraDirector; every capability method has a matching abstract method."""

    @staticmethod
    @abstractmethod
    def direct_camera_for_layers(layers: List[LayerEntity], layer_durations: List[int], canvas_width: int, canvas_height: int, transition_frames: int) -> CameraSequence: ...

    @staticmethod
    @abstractmethod
    def build_camera_entity(kf: CameraKeyframe, canvas_width: int, canvas_height: int) -> CameraEntity: ...

    @staticmethod
    @abstractmethod
    def create_motion_blur_config(speed_px_per_frame: float, threshold: float) -> MotionBlurSystem: ...

    @staticmethod
    @abstractmethod
    def compute_pan_speed(kf_from: CameraKeyframe, kf_to: CameraKeyframe) -> float: ...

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
