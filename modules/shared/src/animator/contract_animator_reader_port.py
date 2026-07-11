# PURPOSE: Port for reading animator entity playback state.

from abc import ABC, abstractmethod

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modules.animator.src.contract_animator_protocol import AnimatorEntityBase
else:
    AnimatorEntityBase = object

from ..common.taxonomy_common_vo import Duration, ScalarVO


class AnimatorReaderPort(ABC):
    """Outbound port for querying an animator entity's playback state."""

    @abstractmethod
    def get_current_frame(self, animator: AnimatorEntityBase) -> ScalarVO: ...

    @abstractmethod
    def get_total_frames(self, animator: AnimatorEntityBase) -> ScalarVO: ...

    @abstractmethod
    def is_playing(self, animator: AnimatorEntityBase) -> bool: ...

    @abstractmethod
    def get_playback_progress(self, animator: AnimatorEntityBase) -> Duration: ...
