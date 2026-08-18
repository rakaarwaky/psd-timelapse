from abc import ABC, abstractmethod
from collections.abc import Mapping, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_vo import CanvasMapping


class DesignMockupProtocol(ABC):
    @abstractmethod
    def build_frame(
        self,
        psd_path: Path,
        mapping: CanvasMapping,
        manifest_layers: Sequence[Mapping[str, object]],
        frame_index: int,
        total_frames: int,
        asset_dir: Path,
    ) -> Sequence[object]:
        """Build ordered, independent design mockup planes for one 9:16 frame."""
