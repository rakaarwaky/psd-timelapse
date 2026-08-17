from pathlib import Path
from typing import Protocol

from PIL import Image

from modules.shared.src.compositor.taxonomy_scene_camera_vo import SceneFrame


class TechnicalRenderingProtocol(Protocol):
    def render(self, scene_frame: SceneFrame, work_dir: Path | None = None) -> Image.Image:
        """Render one complete projected scene frame into RGBA pixels."""
