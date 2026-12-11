"""Renderer domain constants."""

import os
from typing import Final

RENDER_TEXTURE_CACHE_LIMIT: Final = 512
GPU_TEXTURE_CACHE_LIMIT: Final = 64
MAX_TEXTURE_PIXELS: Final = 64 * 1024 * 1024
PERSPECTIVE_COEFF_CACHE_LIMIT: Final = 256
PROGRESS_REPORT_INTERVAL: Final = 10
# Adaptive centered shutter. Projected displacement—not world speed—selects
# 1, 3, or 5 samples automatically, with no user-facing controls.
MOTION_BLUR_LOW_VELOCITY_PX: Final = 0.75
MOTION_BLUR_HIGH_VELOCITY_PX: Final = 4.0
# Per-segment velocity ratio above which a shutter window straddles a
# keyframe boundary (one adjacent segment near-still while the other moves),
# signaling a pose discontinuity that must fall back to a single sample.
MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO: Final = 3.0
MOTION_BLUR_GAMMA: Final = 2.2
MOTION_BLUR_CHUNK_ROWS: Final = 128
CANCEL_WAIT_TIMEOUT_SECONDS: Final = 5
FALLBACK_CRF: Final = 18
FALLBACK_PRESET: Final = "medium"
DEFAULT_PIXEL_FORMAT: Final = "yuv420p"
VAAPI_DEVICE_PATH: Final = "/dev/dri/renderD128"


# R-02: the encode deadline is a runtime knob, not one of the six locked output
# fields. PSD_TL_ENCODE_TIMEOUT overrides it; a missing or non-integer value
# falls back to 300 s, and any override is floored at 30 s.
ENCODING_TIMEOUT_SECONDS: Final = (
    max(30, int(os.environ["PSD_TL_ENCODE_TIMEOUT"]))
    if os.environ.get("PSD_TL_ENCODE_TIMEOUT", "").lstrip("-").isdigit()
    else 300
)
FFMPEG_EVENT_LOOP_UNAVAILABLE: Final = "FFmpeg event loop is not available"
FFMPEG_TIMEOUT_MESSAGE: Final = (
    f"FFmpeg encoding timed out after {ENCODING_TIMEOUT_SECONDS} seconds."
)
FASTSTART_CODECS: Final[frozenset[str]] = frozenset(
    {
        "libx264",
        "libopenh264",
        "mpeg4",
        "libx265",
        "h264_nvenc",
        "h264_vaapi",
        "hevc_vaapi",
    }
)
CRF_CAPABLE_CODECS: Final[frozenset[str]] = frozenset({"libx264", "libx265", "mpeg4"})

# ── OpenGL Shaders ──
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

__all__ = [
    "CANCEL_WAIT_TIMEOUT_SECONDS",
    "CRF_CAPABLE_CODECS",
    "DEFAULT_PIXEL_FORMAT",
    "ENCODING_TIMEOUT_SECONDS",
    "FALLBACK_CRF",
    "FALLBACK_PRESET",
    "FASTSTART_CODECS",
    "FFMPEG_EVENT_LOOP_UNAVAILABLE",
    "FFMPEG_TIMEOUT_MESSAGE",
    "FRAGMENT_SHADER",
    "GPU_TEXTURE_CACHE_LIMIT",
    "MAX_TEXTURE_PIXELS",
    "MOTION_BLUR_CHUNK_ROWS",
    "MOTION_BLUR_GAMMA",
    "MOTION_BLUR_HIGH_VELOCITY_PX",
    "MOTION_BLUR_LOW_VELOCITY_PX",
    "PERSPECTIVE_COEFF_CACHE_LIMIT",
    "PROGRESS_REPORT_INTERVAL",
    "RENDER_TEXTURE_CACHE_LIMIT",
    "VAAPI_DEVICE_PATH",
    "VERTEX_SHADER",
]
