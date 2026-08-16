# PURPOSE: Scripting/PSD parse and render config value objects

from dataclasses import dataclass
from enum import Enum
from typing import Optional

from .taxonomy_scripting_constant import (
    DEFAULT_FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    RENDER_BACKEND_PILLOW,
)


# ── PSD Parse Config ──


class LayerFilterMode(Enum):
    """How to filter PSD layers during parsing."""

    ALL = "all"
    VISIBLE_ONLY = "visible_only"
    TOP_LEVEL_ONLY = "top_level"
    EXCLUDE_GROUPS = "exclude_groups"


@dataclass(frozen=True)
class PSDParseConfig:
    """Configuration for PSD file parsing."""

    max_layer_depth: Optional[int] = None
    filter_mode: LayerFilterMode = LayerFilterMode.ALL
    include_hidden_layers: bool = False
    include_groups: bool = True
    include_adjustment_layers: bool = False
    include_mask_layers: bool = True
    max_file_size_mb: int = 500
    timeout_seconds: int = 300

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024


# ── Render Config ──


@dataclass(frozen=True)
class RenderConfig:
    """Configuration for the rendering pipeline and final video output."""

    backend: str = RENDER_BACKEND_PILLOW
    output_path: str = "./output.mp4"
    width: int = VIDEO_WIDTH
    height: int = VIDEO_HEIGHT
    fps: int = int(DEFAULT_FPS)
    codec: str = "libx264"
    quality: str = "high"
    crf: int = 18
    pixel_format: str = "yuv420p"
    antialiasing: bool = True
    motion_blur: bool = False
    motion_blur_samples: int = 8
    batch_size: int = 16
    max_workers: int = 4
    use_gpu: bool = False

    @property
    def is_parallel(self) -> bool:
        return self.max_workers > 1


__all__ = [
    "LayerFilterMode",
    "PSDParseConfig",
    "RenderConfig",
]
