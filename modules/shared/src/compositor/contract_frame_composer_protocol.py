"""Protocol for frame composition capability."""

from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence

from ..animator.taxonomy_animator_domain_vo import RenderState
from ..common.taxonomy_common_vo import Resolution, ScalarVO, ImageBufferVO
from ..scripting.taxonomy_scripting_timeline_vo import TimelineAction


class FrameComposerProtocol(ABC):
    """Composes layers into frame buffers with blend modes, opacity, and cursors."""

    @abstractmethod
    def compose_frame(
        self,
        layers: Sequence[ImageBufferVO],
        frame_index: ScalarVO,
        resolution: Resolution,
        timeline_actions: Sequence[TimelineAction] | None = None,
    ) -> ImageBufferVO: ...

    @abstractmethod
    def compose_psd_content(
        self, layer_states: Mapping[str, object], resolution: Resolution
    ) -> ImageBufferVO: ...

    @abstractmethod
    def compose_from_render_states(
        self, states: Sequence[RenderState], resolution: Resolution
    ) -> ImageBufferVO: ...
