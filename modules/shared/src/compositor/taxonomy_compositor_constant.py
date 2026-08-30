from typing import Final

from modules.shared.src.common.taxonomy_common_constant import (
    CANVAS_CENTER_X as _CANVAS_CENTER_X,
)
from modules.shared.src.common.taxonomy_common_constant import (
    CANVAS_CENTER_Y as _CANVAS_CENTER_Y,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FPS as _DEFAULT_FPS,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_HEIGHT as _DEFAULT_HEIGHT,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_WIDTH as _DEFAULT_WIDTH,
)

# ── Memory ──
DEFAULT_MEMORY_LIMIT_MB: Final = 512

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

# ── Frame Rate ──
DEFAULT_FPS: Final = _DEFAULT_FPS

# ── CRF (Quality) ──
DEFAULT_CRF: Final = 23

# ── Cursor ──
DEFAULT_CURSOR_OPACITY: Final = 0.8
DEFAULT_CURSOR_SIZE: Final = 20

# ── Content Scale ──
MIN_CONTENT_SCALE: Final = 0.01
MAX_CONTENT_SCALE: Final = 1.0

# ── Scene & Safe Zone ──
SAFE_ZONE_FIT_FACTOR: Final = 0.92
SAFE_ZONE_MARGIN_PX: Final = 24
SAFE_ZONE_MARGIN_RATIO: Final = 0.04
DOCUMENT_SAFE_INSET_PX: Final = 12
DEFAULT_CAMERA_DISTANCE: Final = 1800.0
DEFAULT_CAMERA_TRANSITION_FRAMES: Final = 24

# ── Scene Depth ──
SCENE_DEPTH_STEP: Final = 1.0
# ── Animation Types ──
ANIMATED_TEXTURE_TYPES: Final = frozenset({"brush", "drag"})

# ── Video Codec ──
VIDEO_CODEC_H264: Final = "libx264"
VIDEO_CODEC_H265: Final = "libx265"

# ── Pixel Format ──
PIXEL_FORMAT_YUV420P: Final = "yuv420p"
PIXEL_FORMAT_RGBA: Final = "rgba"

# ── Shaders ──
VERTEX_SHADER: Final = """
#version 330
in vec3 in_position;
in vec2 in_uv;
uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
out vec2 uv;
out vec2 world_xy;
void main() {
    uv = vec2(in_uv.x, 1.0 - in_uv.y);
    world_xy = (model * vec4(in_position, 1.0)).xy;
    gl_Position = projection * view * model * vec4(in_position, 1.0);
}
"""

FRAGMENT_SHADER: Final = """
#version 330
uniform sampler2D source_texture;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    vec4 tex = texture(source_texture, uv);
    if (tex.a <= 0.0) {
        discard;
    }
    frag_color = tex;
}
"""

# ── Camera Tuning ──
CAMERA_DAMPING_FACTOR: Final = 0.85
CAMERA_PAN_ATTENUATION: Final = 1.0
CAMERA_PAN_BOUND: Final = 600.0
CAMERA_ZOOM_MIN: Final = 1.0
CAMERA_ZOOM_MAX: Final = 2.5
UI_PARALLAX_FACTOR: Final = 0.5
UI_OVERSCAN_MARGIN: Final = 1.15

# ── Debug Renderer ──
TILE_SIZE: Final = 32
SAFE_GRID_DIVISIONS: Final = 4

# ── Manifest UI ──
BRUSH_OBJECT_RADIUS_SCALE: Final = 0.28
BRUSH_MIN_RADIUS: Final = 8.0
MOUSE_POINTER_SIZE: Final = 96

# ── Texture Store ──
TEXTURE_STORE_LIMIT: Final = 512

# ── Brush Reveal & Caches ──
REVEAL_AXIS_Y: Final = "y"
REVEAL_AXIS_X: Final = "x"
SILHOUETTE_CACHE_LIMIT: Final = 32
REVEAL_CACHE_LIMIT: Final = 512

# ── Photoshop UI Shell (reference space) ──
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
CANVAS_COLOR: Final = (83, 83, 83, 255)
PANEL_COLOR: Final = (38, 38, 38, 255)
TOOLBAR_COLOR: Final = (43, 43, 43, 255)
BORDER_COLOR: Final = (62, 62, 62, 255)
TEXT_COLOR: Final = (224, 224, 224, 255)
MUTED_COLOR: Final = (149, 149, 149, 255)
ACCENT_COLOR: Final = (38, 128, 235, 255)
SELECTED_COLOR: Final = (61, 61, 61, 255)
LAYER_ROW_HEIGHT: Final = 66
DOCUMENT_FILL_SCALE: Final = 1.54
LEFT_TOOLBAR_ICONS: Final = (
    "icon_move.png",
    "icon_marquee.png",
    "icon_lasso.png",
    "icon_wand.png",
    "icon_crop.png",
    "icon_brush.png",
    "icon_eraser.png",
    "icon_gradient.png",
    "icon_eyedropper.png",
    "icon_text.png",
    "icon_hand.png",
    "icon_zoom.png",
    "icon_mac_cursor.png",
)
LEFT_TOOLBAR_YS: Final = (
    112,
    187,
    262,
    337,
    412,
    487,
    562,
    637,
    712,
    787,
    862,
    937,
    1012,
)
SIDEBAR_ICONS: Final = (
    "icon_layer.png",
    "icon_setting.png",
    "icon_color_palette.png",
    "icon_history.png",
)
SIDEBAR_YS: Final = (112, 180, 248, 316)
STATIC_SHELL_CACHE_LIMIT: Final = 16
THUMBNAIL_CACHE_LIMIT: Final = 256
DYNAMIC_SHELL_CACHE_LIMIT: Final = 64

# ── Messages ──
OUTPUT_SIZE_ERROR: Final = "Output size must be positive"

__all__ = [
    "ACCENT_COLOR",
    "ANIMATED_TEXTURE_TYPES",
    "BORDER_COLOR",
    "BRUSH_MIN_RADIUS",
    "BRUSH_OBJECT_RADIUS_SCALE",
    "CAMERA_DAMPING_FACTOR",
    "CAMERA_PAN_ATTENUATION",
    "CAMERA_PAN_BOUND",
    "CAMERA_ZOOM_MAX",
    "CAMERA_ZOOM_MIN",
    "CANONICAL_ANIMATOR_HEIGHT",
    "CANONICAL_ANIMATOR_WIDTH",
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "CANVAS_COLOR",
    "DEFAULT_CAMERA_DISTANCE",
    "DEFAULT_CAMERA_TRANSITION_FRAMES",
    "DEFAULT_CRF",
    "DEFAULT_CURSOR_OPACITY",
    "DEFAULT_CURSOR_SIZE",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_MEMORY_LIMIT_MB",
    "DEFAULT_WIDTH",
    "DOCUMENT_BOTTOM_RATIO",
    "DOCUMENT_FILL_SCALE",
    "DOCUMENT_LEFT_RATIO",
    "DOCUMENT_RECT",
    "DOCUMENT_RIGHT_RATIO",
    "DOCUMENT_SAFE_INSET_PX",
    "DOCUMENT_TOP_RATIO",
    "DYNAMIC_SHELL_CACHE_LIMIT",
    "FRAGMENT_SHADER",
    "LAYERS_PANEL_WIDTH_RATIO",
    "LAYER_ROW_HEIGHT",
    "LEFT_TOOLBAR_ICONS",
    "LEFT_TOOLBAR_RIGHT",
    "LEFT_TOOLBAR_YS",
    "MAX_CONTENT_SCALE",
    "MIN_CONTENT_SCALE",
    "MIN_LAYERS_PANEL_HEIGHT",
    "MOUSE_POINTER_SIZE",
    "MUTED_COLOR",
    "OUTPUT_SIZE_ERROR",
    "PANEL_COLOR",
    "PIXEL_FORMAT_RGBA",
    "PIXEL_FORMAT_YUV420P",
    "REFERENCE_SIZE",
    "REVEAL_AXIS_X",
    "REVEAL_AXIS_Y",
    "REVEAL_CACHE_LIMIT",
    "SAFE_GRID_DIVISIONS",
    "SAFE_ZONE_FIT_FACTOR",
    "SAFE_ZONE_MARGIN_PX",
    "SAFE_ZONE_MARGIN_RATIO",
    "SCENE_DEPTH_STEP",
    "SELECTED_COLOR",
    "SIDEBAR_ICONS",
    "SIDEBAR_YS",
    "SILHOUETTE_CACHE_LIMIT",
    "STATIC_SHELL_CACHE_LIMIT",
    "TEXTURE_STORE_LIMIT",
    "TEXT_COLOR",
    "THUMBNAIL_CACHE_LIMIT",
    "TILE_SIZE",
    "TOOLBAR_COLOR",
    "UI_OVERSCAN_MARGIN",
    "UI_PARALLAX_FACTOR",
    "VERTEX_SHADER",
    "VIDEO_CODEC_H264",
    "VIDEO_CODEC_H265",
    "WORKSPACE_TOP",
]
