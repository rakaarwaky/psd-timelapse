"""Protocol for frame composition capability."""

from abc import ABC, abstractmethod
from typing import List, Optional

from ..common.taxonomy_common_vo import Resolution, ScalarVO, ImageBufferVO


class FrameComposerProtocol(ABC):
    """Composes layers into frame buffers with blend modes, opacity, and cursors."""

    @abstractmethod
    def compose_frame(self, layers: List[ImageBufferVO], frame_index: ScalarVO, resolution: Resolution, timeline_actions: Optional[List[str]] = None) -> ImageBufferVO: ...

    @abstractmethod
    def compose_psd_content(self, layer_states: dict, resolution: Resolution) -> ImageBufferVO: ...

    @abstractmethod
    def compose_from_render_states(self, states: list, resolution: Resolution) -> ImageBufferVO: ...
