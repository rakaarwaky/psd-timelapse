# PURPOSE: Protocol for camera direction

from abc import ABC, abstractmethod

from typing import List

from ..animator.taxonomy_animator_domain_vo import (
    LayerEntity,
    MotionBlurSystem,
)
from ..animator.taxonomy_animator_camera_entity import CameraSequence



class CameraDirectorProtocol(ABC):
    """Outbound port for camera direction and sequencing."""

    @abstractmethod
    def direct_camera_for_layers(
        self,
        layers: List[LayerEntity],
        layer_durations: List[int],
        canvas_width: int,
        canvas_height: int,
        transition_frames: int = 12,
    ) -> CameraSequence: ...

    @abstractmethod
    def build_camera_entity(
        self, layers: List[LayerEntity], transition_frames: int
    ) -> object: ...

    @abstractmethod
    def create_motion_blur_config(self) -> MotionBlurSystem: ...
