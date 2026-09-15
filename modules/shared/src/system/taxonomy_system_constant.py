"""Literal constants for the local P0 System controller."""

from typing import Final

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

# ── Configuration File Discovery ──
CONFIG_FILE_NAME: Final = "config.json"
WORKSPACE_DIR_NAME: Final = ".psdtimelapse"
CONFIG_ENV_VAR: Final = "PSD_TIMELAPSE_CONFIG"

# ── Configuration Schema ──
# Version of the config document shape, not of the product. Bumping it means the
# keys below changed meaning and an old file needs an explicit migration.
CONFIG_SCHEMA_KEY: Final = "schema_version"
CONFIG_SCHEMA_VERSION: Final = 1

# ── Certified Output Spec (locked; PRD.md:48, PRD.md:59, PRD.md:236) ──
# These fields describe the certified product output, so they are constants and
# not settings: an override would silently ship non-conforming MP4s.
LOCKED_CONFIG_FIELDS: Final = frozenset(
    {"width", "height", "fps", "crf", "codec", "pixel_format"}
)
LOCKED_CONFIG_REASON: Final = (
    "certified output spec (PRD.md:48, PRD.md:59, PRD.md:236)"
)
OVERRIDABLE_CONFIG_FIELDS: Final = frozenset(
    {"preset", "output_dir", "workspace_dir", "cleanup_on_failure"}
)


__all__ = [
    "CONFIG_ENV_VAR",
    "CONFIG_FILE_NAME",
    "CONFIG_SCHEMA_KEY",
    "CONFIG_SCHEMA_VERSION",
    "DEFAULT_CODEC",
    "DEFAULT_CRF",
    "DEFAULT_FRAME_RATE",
    "DEFAULT_OUTPUT_HEIGHT",
    "DEFAULT_OUTPUT_SUFFIX",
    "DEFAULT_OUTPUT_WIDTH",
    "DEFAULT_PIXEL_FORMAT",
    "DEFAULT_PRESET",
    "LOCKED_CONFIG_FIELDS",
    "LOCKED_CONFIG_REASON",
    "OVERRIDABLE_CONFIG_FIELDS",
    "SUPPORTED_INPUT_SUFFIX",
    "WORKSPACE_DIR_NAME",
    "WorkspaceInitResult",
]
