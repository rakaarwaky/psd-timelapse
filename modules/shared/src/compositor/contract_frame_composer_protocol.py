"""Protocol for frame composition capability."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class FrameComposerProtocol(ABC):
    """Composes layers into frame buffers with blend modes and opacity."""

    @staticmethod
    @abstractmethod
    def compose_frame(
        layers: List[Any], frame_index: int, resolution: Any,
        timeline_actions: Optional[List[Any]] = None,
    ) -> Any: ...

    @staticmethod
    @abstractmethod
    def build_compositing_manifest(
        layers: List[Any], resolution: Any, fps: int = 30, total_frames: int = 0,
    ) -> Any: ...
