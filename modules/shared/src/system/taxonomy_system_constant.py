"""Literal constants for the local P0 System controller."""

from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FRAME_RATE as _DEFAULT_FRAME_RATE,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_OUTPUT_HEIGHT as _DEFAULT_OUTPUT_HEIGHT,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_OUTPUT_WIDTH as _DEFAULT_OUTPUT_WIDTH,
)

DEFAULT_OUTPUT_WIDTH = _DEFAULT_OUTPUT_WIDTH
DEFAULT_OUTPUT_HEIGHT = _DEFAULT_OUTPUT_HEIGHT
DEFAULT_FRAME_RATE = _DEFAULT_FRAME_RATE
DEFAULT_CODEC = "libx264"
DEFAULT_CRF = 18
DEFAULT_PRESET = "veryfast"
DEFAULT_PIXEL_FORMAT = "yuv420p"
DEFAULT_OUTPUT_SUFFIX = ".mp4"
SUPPORTED_INPUT_SUFFIX = ".psd"
WorkspaceInitResult = dict[str, str]


__all__ = [
    "DEFAULT_CODEC",
    "DEFAULT_CRF",
    "DEFAULT_FRAME_RATE",
    "DEFAULT_OUTPUT_HEIGHT",
    "DEFAULT_OUTPUT_SUFFIX",
    "DEFAULT_OUTPUT_WIDTH",
    "DEFAULT_PIXEL_FORMAT",
    "DEFAULT_PRESET",
    "SUPPORTED_INPUT_SUFFIX",
    "WorkspaceInitResult",
]
