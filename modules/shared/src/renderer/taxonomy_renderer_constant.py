"""Renderer domain constants."""

from typing import Final

RENDER_TEXTURE_CACHE_LIMIT: Final = 512
PROGRESS_REPORT_INTERVAL: Final = 10
ENCODING_TIMEOUT_SECONDS: Final = 300
CANCEL_WAIT_TIMEOUT_SECONDS: Final = 5
FALLBACK_CRF: Final = 18
FALLBACK_PRESET: Final = "medium"
DEFAULT_PIXEL_FORMAT: Final = "yuv420p"
VAAPI_DEVICE_PATH: Final = "/dev/dri/renderD128"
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
    }
)
CRF_CAPABLE_CODECS: Final[frozenset[str]] = frozenset(
    {"libx264", "libx265", "mpeg4"}
)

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
    "PROGRESS_REPORT_INTERVAL",
    "RENDER_TEXTURE_CACHE_LIMIT",
    "VAAPI_DEVICE_PATH",
]
