"""Compositor module constants — all domain values in one place."""

from typing import Final

# ── Memory ──
DEFAULT_MEMORY_LIMIT_MB: Final = 512

# ── Resolution ──
DEFAULT_WIDTH: Final = 1080
DEFAULT_HEIGHT: Final = 1920
CANONICAL_ANIMATOR_WIDTH: Final = 1920.0
CANONICAL_ANIMATOR_HEIGHT: Final = 1080.0
CANVAS_CENTER_X: Final = 960.0
CANVAS_CENTER_Y: Final = 540.0

# ── Canvas Ratios ──
DOCUMENT_LEFT_RATIO: Final = 0.10
DOCUMENT_RIGHT_RATIO: Final = 0.90
DOCUMENT_TOP_RATIO: Final = 0.135
DOCUMENT_BOTTOM_RATIO: Final = 0.559375
LAYERS_PANEL_WIDTH_RATIO: Final = 0.52
MIN_LAYERS_PANEL_HEIGHT: Final = 420.0

# ── Frame Rate ──
DEFAULT_FPS: Final = 30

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
DEFAULT_CAMERA_DISTANCE: Final = 1800.0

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
uniform int clip_enabled;
uniform vec4 clip_bounds;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    if (clip_enabled == 1 && (world_xy.x < clip_bounds.x || world_xy.x > clip_bounds.z || world_xy.y < clip_bounds.y || world_xy.y > clip_bounds.w)) {
        discard;
    }
    frag_color = texture(source_texture, uv);
}
"""

__all__ = [
    "ANIMATED_TEXTURE_TYPES",
    "CANONICAL_ANIMATOR_HEIGHT",
    "CANONICAL_ANIMATOR_WIDTH",
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "DEFAULT_CAMERA_DISTANCE",
    "DEFAULT_CRF",
    "DEFAULT_CURSOR_OPACITY",
    "DEFAULT_CURSOR_SIZE",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_MEMORY_LIMIT_MB",
    "DEFAULT_WIDTH",
    "DOCUMENT_BOTTOM_RATIO",
    "DOCUMENT_LEFT_RATIO",
    "DOCUMENT_RIGHT_RATIO",
    "DOCUMENT_TOP_RATIO",
    "FRAGMENT_SHADER",
    "LAYERS_PANEL_WIDTH_RATIO",
    "MAX_CONTENT_SCALE",
    "MIN_CONTENT_SCALE",
    "MIN_LAYERS_PANEL_HEIGHT",
    "PIXEL_FORMAT_RGBA",
    "PIXEL_FORMAT_YUV420P",
    "SAFE_ZONE_FIT_FACTOR",
    "VERTEX_SHADER",
    "VIDEO_CODEC_H264",
    "VIDEO_CODEC_H265",
]

# ── Camera Tuning ──
CAMERA_DAMPING_FACTOR = 0.05
CAMERA_ZOOM_MIN = 1.0
CAMERA_ZOOM_MAX = 1.03
