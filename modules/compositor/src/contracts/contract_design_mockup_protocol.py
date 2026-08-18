from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Protocol

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping


class DesignMockupProtocol(Protocol):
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
