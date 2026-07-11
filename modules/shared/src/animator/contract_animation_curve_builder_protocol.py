# PURPOSE: Protocol for animation curve building

from abc import ABC, abstractmethod

from collections.abc import Sequence

from ..common.taxonomy_common_vo import AnimationCurve, Keyframe
from ..animator.taxonomy_animator_domain_vo import MotionPath


class AnimationCurveBuilderProtocol(ABC):
    """Outbound port for animation curve construction."""

    @abstractmethod
    def build_animation_curves(
        self, motion_paths: Sequence[MotionPath]
    ) -> Sequence[AnimationCurve]: ...

    @abstractmethod
    def extract_keyframes(self, path: MotionPath) -> Sequence[Keyframe]: ...
