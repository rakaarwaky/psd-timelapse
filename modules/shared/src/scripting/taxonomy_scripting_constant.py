"""
Shared scripting business constants.

These values are used across scripting capabilities and may be referenced
by other modules that need scripting-specific thresholds.
"""

FPS = 30.0
MANIFEST_HEADER = "manifest"
PROJECT_KEY_PATTERN = r"^[A-Z]{4,8}$"
DEFAULT_PROJECT_KEY = "PSDTL"
BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
FADE_DURATION = 2.0
INSTANT_DURATION = 0.5
DEFAULT_ACTION_DURATION = 2.0
HOLD_DURATION = 0.5
INTRO_DURATION = 1.5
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
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
MIN_LAYER_DURATION = 0.5
MAX_LAYER_DURATION = 6.0
DEFAULT_FPS = 30.0
LAYER_CATEGORIES = ("BACKGROUND", "SUBJECT", "OVERLAY", "TEXT", "SKETCH")
NARRATIVE_ARCS = ("BUILDUP", "CLIMAX", "RESOLUTION")
TEMPERAMENT_STYLES = ("CAUTIOUS", "DELIBERATE", "CONFIDENT", "RAPID")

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
    "BRUSH_DURATION",
    "DRAG_DURATION",
    "FADE_DURATION",
    "INSTANT_DURATION",
    "DEFAULT_ACTION_DURATION",
    "HOLD_DURATION",
    "INTRO_DURATION",
    "OUTRO_DURATION",
    "MIN_DURATION",
    "MAX_DURATION",
    "SCRIPTING_MODULE_NAME",
    "BACKGROUND_COVERAGE_THRESHOLD",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "VERTICAL_ASPECT_RATIO_THRESHOLD",
    "VIDEO_WIDTH",
    "VIDEO_HEIGHT",
    "FPS",
    "MANIFEST_HEADER",
    "PROJECT_KEY_PATTERN",
    "DEFAULT_PROJECT_KEY",
    "MIN_LAYER_DURATION",
    "MAX_LAYER_DURATION",
    "DEFAULT_FPS",
    "LAYER_CATEGORIES",
    "NARRATIVE_ARCS",
    "TEMPERAMENT_STYLES",
    "RENDER_BACKEND_PILLOW",
    "RENDER_BACKEND_NUMPY",
    "RENDER_BACKEND_OPENCV",
    "STATUS_OK",
    "STATUS_ERROR",
    "STATUS_MISSING",
    "OPPOSITE",
    "AXIS_POOL",
]
