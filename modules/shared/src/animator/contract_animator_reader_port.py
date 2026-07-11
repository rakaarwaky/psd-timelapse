# PURPOSE: Port for reading animator entity playback state.

from abc import ABC, abstractmethod

from ..common.taxonomy_common_vo import AnimationPath
from .taxonomy_animator_entity import AnimatorEntityBase


class AnimatorReaderPort(ABC):
    """Outbound port for querying an animator entity's playback state."""

    @abstractmethod
    def get_current_frame(self, animator: AnimatorEntityBase) -> int: ...

    @abstractmethod
    def get_total_frames(self, animator: AnimatorEntityBase) -> int: ...

    @abstractmethod
    def is_playing(self, animator: AnimatorEntityBase) -> bool: ...

    @abstractmethod
    def get_playback_progress(self, animator: AnimatorEntityBase) -> float: ...
