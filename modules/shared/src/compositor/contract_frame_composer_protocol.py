"""Protocol for frame composition capability."""

from abc import ABC, abstractmethod
from typing import Any, List, Optional

from ..common.taxonomy_common_vo import Resolution, ScalarVO


class FrameComposerProtocol(ABC):
    """Composes layers into frame buffers with blend modes, opacity, and cursors."""

    @abstractmethod
    def compose_frame(self, layers: List[Any], frame_index: int, resolution: Any, timeline_actions: Optional[List[Any]] = None) -> Any: ...

    @abstractmethod
    def compose_psd_content(self, layer_states: dict[str, Any], find_layer_func: Any, **kwargs: Any) -> Any: ...

    @abstractmethod
    def compose_from_render_states(self, states: list[Any], find_layer_func: Any, **kwargs: Any) -> Any: ...
