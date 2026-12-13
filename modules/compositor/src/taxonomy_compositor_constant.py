from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from modules.shared.src.taxonomy_common_constant import (
    CANVAS_CENTER_X as _CANVAS_CENTER_X,
)
from modules.shared.src.taxonomy_common_constant import (
    CANVAS_CENTER_Y as _CANVAS_CENTER_Y,
)
from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_FPS as _DEFAULT_FPS,
)
from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_HEIGHT as _DEFAULT_HEIGHT,
)
from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_WIDTH as _DEFAULT_WIDTH,
)

# ── Memory ──
DEFAULT_MEMORY_LIMIT_MB: Final = 2048
# PSD extraction materializes every visible root raster (plus its RGBA
# conversion) at once, so scene memory scales with the sum of layer pixel
# areas rather than the compressed file size. The decoded-layer budget ties
# that peak to the run's memory limit: extraction refuses a document whose
# visible root layers would already claim it, with an actionable error,
# instead of letting the process die mid-render (or mid-composite).
PSD_EXTRACTION_MAX_BYTES: Final = DEFAULT_MEMORY_LIMIT_MB * 1024 * 1024

# ── Resolution ──
DEFAULT_WIDTH: Final = _DEFAULT_WIDTH
DEFAULT_HEIGHT: Final = _DEFAULT_HEIGHT
CANONICAL_ANIMATOR_WIDTH: Final = 1920.0
CANONICAL_ANIMATOR_HEIGHT: Final = 1080.0
CANVAS_CENTER_X: Final = _CANVAS_CENTER_X
CANVAS_CENTER_Y: Final = _CANVAS_CENTER_Y

# ── Canvas Ratios ──
DOCUMENT_LEFT_RATIO: Final = 0.10
DOCUMENT_RIGHT_RATIO: Final = 0.90
DOCUMENT_TOP_RATIO: Final = 0.135
DOCUMENT_BOTTOM_RATIO: Final = 0.559375
LAYERS_PANEL_WIDTH_RATIO: Final = 0.52
MIN_LAYERS_PANEL_HEIGHT: Final = 420.0
# The panel band is sized from the canvas width; on landscape or short layouts
# that derived height can exceed the space left under the document viewport and
# push the panel top above the document top, inverting the safe-area rects. The
# band may never take more than this fraction of the output height (X-C3).
LAYERS_PANEL_MAX_HEIGHT_RATIO: Final = 0.5

# ── Frame Rate ──
DEFAULT_FPS: Final = _DEFAULT_FPS

# ── Cursor ──

# ── Content Scale ──

# ── Scene & Safe Zone ──
SAFE_ZONE_FIT_FACTOR: Final = 0.92
SAFE_ZONE_MARGIN_PX: Final = 24
SAFE_ZONE_MARGIN_RATIO: Final = 0.04
DOCUMENT_SAFE_INSET_PX: Final = 12
DEFAULT_CAMERA_DISTANCE: Final = 1800.0

# ── Scene Depth ──
SCENE_DEPTH_STEP: Final = 1.0
# The document canvas sits behind every animated plane at this depth.
DOCUMENT_CANVAS_PLANE_Z: Final = -100.0

# ── Animation Types ──
ANIMATED_TEXTURE_TYPES: Final = frozenset({"brush", "drag"})

SENSOR_HEIGHT_MM: Final = 36.0
INTERACTION_PLANE_Z: Final = 100.0
# ── Camera Tuning ──
DEFAULT_FOCAL_LENGTH: Final = 52.0
CAMERA_PAN_BOUND: Final = 600.0
CAMERA_ZOOM_MIN: Final = 1.0
CAMERA_ZOOM_MAX: Final = 3.2
# Automatic outro direction: begin the pull-back before the final action ends,
# retain a little camera energy, then settle exactly on the overview.
OUTRO_CAMERA_LEAD_FRAMES: Final = 18
OUTRO_CAMERA_SETTLE_FRAMES: Final = 54
OUTRO_CAMERA_RESIDUAL_ZOOM: Final = 0.035
OUTRO_CAMERA_DRIFT_MAX: Final = 24.0

# AN-05: camera and cursor trail the primary artwork by a few frames. These are
# deterministic temporal offsets, not runtime state, so random-access rendering
# produces the same frame as sequential rendering.
CAMERA_FOLLOW_THROUGH_FRAMES: Final = 3
CURSOR_FOLLOW_THROUGH_FRAMES: Final = 2
CURSOR_FOLLOW_THROUGH_STRENGTH: Final = 0.35

# ── Debug Renderer ──
TILE_SIZE: Final = 32
SAFE_GRID_DIVISIONS: Final = 4

# ── Manifest UI ──
BRUSH_OBJECT_RADIUS_SCALE: Final = 0.28
BRUSH_MIN_RADIUS: Final = 8.0
MOUSE_POINTER_SIZE: Final = 96
# Arrow-tip hotspot inside the MOUSE_POINTER_SIZE tile, measured on
# assets/macos_cursor.png after the LANCZOS resize (alpha>128 mask min) so
# the tip — not the sprite corner — lands on the recorded pointer point.
MOUSE_POINTER_HOTSPOT: Final = (4, 5)

# ── Texture Store ──
TEXTURE_STORE_LIMIT: Final = 512
TEXTURE_STORE_MAX_BYTES: Final = 128 * 1024 * 1024

# ── Brush Reveal & Caches ──
REVEAL_AXIS_Y: Final = "y"
REVEAL_AXIS_X: Final = "x"
SILHOUETTE_CACHE_LIMIT: Final = 32
REVEAL_CACHE_LIMIT: Final = 512
REVEAL_CACHE_MAX_BYTES: Final = 128 * 1024 * 1024
SILHOUETTE_CACHE_MAX_BYTES: Final = 32 * 1024 * 1024

# ── Background & Canvas Colours ──
# The document canvas is painted by the compositor behind the artwork planes,
# and the workspace background fills the rest of the frame.  These two colours
# are the only persistent fills the rasteriser ever writes.
CANVAS_COLOR: Final = (83, 83, 83, 255)
PANEL_COLOR: Final = (38, 38, 38, 255)

# ── Reference Space & Document Rect (geometry) ──
REFERENCE_SIZE: Final = (706, 1600)
DOCUMENT_RECT: Final = (
    round(REFERENCE_SIZE[0] * DOCUMENT_LEFT_RATIO),
    round(REFERENCE_SIZE[1] * DOCUMENT_TOP_RATIO),
    round(REFERENCE_SIZE[0] * DOCUMENT_RIGHT_RATIO),
    round(REFERENCE_SIZE[1] * DOCUMENT_BOTTOM_RATIO),
)
WORKSPACE_TOP: Final = 83
LEFT_TOOLBAR_RIGHT: Final = 58
RIGHT_TOOLBAR_LEFT: Final = 648

# ── Debug Visualiser Colours ──
DEBUG_PLATE_FILL: Final = (38, 38, 38, 230)
DEBUG_INK: Final = (224, 224, 224, 255)
DEBUG_INK_SOFT: Final = (224, 224, 224, 220)
DEBUG_OUTPUT_BORDER_WIDTH: Final = 8
DEBUG_SHEET_BACKDROP: Final = (38, 38, 38, 255)
DEBUG_CHECKER_LIGHT: Final = (220, 220, 220, 255)
DEBUG_CHECKER_DARK: Final = (185, 185, 185, 255)
DEBUG_SAFE_AREA_LINE: Final = (40, 220, 120, 255)
DEBUG_SAFE_AREA_GRID: Final = (40, 150, 220, 220)
DEBUG_CENTER_CROSS: Final = (235, 35, 45, 255)
DEBUG_REGION_OUTLINES: Final[Mapping[str, tuple[tuple[int, int, int, int], int]]] = (
    MappingProxyType(
        {
            "header": ((255, 110, 110, 255), 4),
            "workspace": ((90, 190, 255, 255), 3),
            "left_toolbar": ((70, 150, 255, 255), 4),
            "right_toolbar": ((170, 100, 255, 255), 4),
            "document_viewport": ((250, 190, 20, 255), 6),
            "layers_panel": ((180, 120, 255, 255), 4),
        }
    )
)

# ── Messages ──
OUTPUT_SIZE_ERROR: Final = "Output size must be positive"

__all__ = [
    "ANIMATED_TEXTURE_TYPES",
    "BRUSH_MIN_RADIUS",
    "BRUSH_OBJECT_RADIUS_SCALE",
    "CAMERA_FOLLOW_THROUGH_FRAMES",
    "CAMERA_PAN_BOUND",
    "CAMERA_ZOOM_MAX",
    "CAMERA_ZOOM_MIN",
    "CANONICAL_ANIMATOR_HEIGHT",
    "CANONICAL_ANIMATOR_WIDTH",
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "CANVAS_COLOR",
    "CURSOR_FOLLOW_THROUGH_FRAMES",
    "CURSOR_FOLLOW_THROUGH_STRENGTH",
    "DEBUG_CENTER_CROSS",
    "DEBUG_CHECKER_DARK",
    "DEBUG_CHECKER_LIGHT",
    "DEBUG_INK",
    "DEBUG_INK_SOFT",
    "DEBUG_OUTPUT_BORDER_WIDTH",
    "DEBUG_PLATE_FILL",
    "DEBUG_REGION_OUTLINES",
    "DEBUG_SAFE_AREA_GRID",
    "DEBUG_SAFE_AREA_LINE",
    "DEBUG_SHEET_BACKDROP",
    "DEFAULT_CAMERA_DISTANCE",
    "DEFAULT_FOCAL_LENGTH",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_MEMORY_LIMIT_MB",
    "DEFAULT_WIDTH",
    "DOCUMENT_BOTTOM_RATIO",
    "DOCUMENT_LEFT_RATIO",
    "DOCUMENT_RECT",
    "DOCUMENT_RIGHT_RATIO",
    "DOCUMENT_SAFE_INSET_PX",
    "DOCUMENT_TOP_RATIO",
    "INTERACTION_PLANE_Z",
    "LAYERS_PANEL_MAX_HEIGHT_RATIO",
    "LAYERS_PANEL_WIDTH_RATIO",
    "LEFT_TOOLBAR_RIGHT",
    "MIN_LAYERS_PANEL_HEIGHT",
    "MOUSE_POINTER_HOTSPOT",
    "MOUSE_POINTER_SIZE",
    "OUTRO_CAMERA_DRIFT_MAX",
    "OUTRO_CAMERA_LEAD_FRAMES",
    "OUTRO_CAMERA_RESIDUAL_ZOOM",
    "OUTRO_CAMERA_SETTLE_FRAMES",
    "PANEL_COLOR",
    "PSD_EXTRACTION_MAX_BYTES",
    "REFERENCE_SIZE",
    "REVEAL_AXIS_X",
    "REVEAL_AXIS_Y",
    "REVEAL_CACHE_LIMIT",
    "REVEAL_CACHE_MAX_BYTES",
    "SAFE_GRID_DIVISIONS",
    "SAFE_ZONE_FIT_FACTOR",
    "SAFE_ZONE_MARGIN_PX",
    "SAFE_ZONE_MARGIN_RATIO",
    "SCENE_DEPTH_STEP",
    "SENSOR_HEIGHT_MM",
    "SILHOUETTE_CACHE_LIMIT",
    "SILHOUETTE_CACHE_MAX_BYTES",
    "TEXTURE_STORE_LIMIT",
    "TEXTURE_STORE_MAX_BYTES",
    "TILE_SIZE",
    "WORKSPACE_TOP",
]
