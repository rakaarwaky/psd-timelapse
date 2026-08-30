from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FRAME_RATE,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
)

FPS = DEFAULT_FRAME_RATE
MANIFEST_HEADER = "manifest"
PROJECT_KEY_PATTERN = r"^[A-Z]{4,8}$"
DEFAULT_PROJECT_KEY = "PSDTL"
BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
CLIP_MASK_DURATION_SECONDS = 0.5
DEFAULT_ACTION_DURATION = 2.0
HOLD_DURATION = 0.5
INTRO_DURATION = 1.0
OUTRO_DURATION = 1.5
MIN_DURATION = 2.0
MAX_DURATION = 6.0
SCRIPTING_MODULE_NAME = "scripting"
BACKGROUND_COVERAGE_THRESHOLD = 0.8
HORIZONTAL_ASPECT_RATIO_THRESHOLD = 2.0
VERTICAL_ASPECT_RATIO_THRESHOLD = 1.0 / 2.0
# A layer is considered "diagonal" (and thus not a clean BRUSH axis) when its
# oriented major-axis angle is within this many degrees of 45° or 135°.
DIAGONAL_ANGLE_TOLERANCE = 22.5
VIDEO_WIDTH = DEFAULT_WIDTH
VIDEO_HEIGHT = DEFAULT_HEIGHT
DEFAULT_FPS = DEFAULT_FRAME_RATE

# ── Render Backend (library-choice config) ──
RENDER_BACKEND_PILLOW = "pillow"
RENDER_BACKEND_NUMPY = "numpy"
RENDER_BACKEND_OPENCV = "opencv"

STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"

# --- Motion / Direction Alternation ---
OPPOSITE = {
    "left": "right",
    "right": "left",
    "top": "bottom",
    "bottom": "top",
    "top-left": "bottom-right",
    "bottom-right": "top-left",
    "top-right": "bottom-left",
    "bottom-left": "top-right",
}

AXIS_POOL = {
    "horizontal": ("left", "right"),
    "vertical": ("top", "bottom"),
    "diagonal": ("top-left", "top-right", "bottom-left", "bottom-right"),
}

__all__ = [
    "AXIS_POOL",
    "BACKGROUND_COVERAGE_THRESHOLD",
    "BRUSH_DURATION",
    "CLIP_MASK_DURATION_SECONDS",
    "DEFAULT_ACTION_DURATION",
    "DEFAULT_FPS",
    "DEFAULT_PROJECT_KEY",
    "DRAG_DURATION",
    "FPS",
    "HOLD_DURATION",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "INTRO_DURATION",
    "MANIFEST_HEADER",
    "MAX_DURATION",
    "MIN_DURATION",
    "OPPOSITE",
    "OUTRO_DURATION",
    "PROJECT_KEY_PATTERN",
    "RENDER_BACKEND_NUMPY",
    "RENDER_BACKEND_OPENCV",
    "RENDER_BACKEND_PILLOW",
    "SCRIPTING_MODULE_NAME",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "STATUS_OK",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
]
