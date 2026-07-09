# PURPOSE: Rendering configuration value objects

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


# ── Video Codec ──


class VideoCodec(Enum):
    """Supported video codecs for output."""

    H264 = "libx264"
    H265 = "libx265"
    VP9 = "libvpx-vp9"
    AV1 = "libaom-av1"

    @property
    def is_modern(self) -> bool:
        return self in (VideoCodec.H265, VideoCodec.AV1)

    @property
    def file_extension(self) -> str:
        return "mp4" if self in (VideoCodec.H264, VideoCodec.H265) else "webm"


# ── Pixel Format ──


class PixelFormat(Enum):
    """FFmpeg pixel formats for output."""

    YUV420P = "yuv420p"
    YUV422P = "yuv422p"
    YUV444P = "yuv444p"
    RGB24 = "rgb24"
    RGBA = "rgba"

    @property
    def is_chroma_subsampled(self) -> bool:
        return self in (PixelFormat.YUV420P, PixelFormat.YUV422P)


# ── Output Quality ──


class QualityPreset(Enum):
    """FFmpeg CRF quality presets."""

    LOSSLESS = 0
    HIGH = 18
    MEDIUM = 23
    LOW = 28

    @property
    def is_visually_lossless(self) -> bool:
        return self.value <= 20


# ── Video Output Config ──


@dataclass(frozen=True)
class VideoOutputConfig:
    """Complete video encoding configuration."""

    width: int = 1920
    height: int = 1080
    frame_rate: int = 30
    codec: VideoCodec = VideoCodec.H264
    quality: QualityPreset = QualityPreset.HIGH
    pixel_format: PixelFormat = PixelFormat.YUV420P
    audio_enabled: bool = False

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Output dimensions must be positive")
        if self.frame_rate <= 0:
            raise ValueError("Frame rate must be positive")

    @property
    def total_pixels(self) -> int:
        return self.width * self.height

    @property
    def is_hd(self) -> bool:
        return self.width >= 1280 and self.height >= 720

    @property
    def is_full_hd(self) -> bool:
        return self.width >= 1920 and self.height >= 1080

    @property
    def is_4k(self) -> bool:
        return self.width >= 3840 and self.height >= 2160

    @property
    def crf_value(self) -> int:
        return self.quality.value

    def to_ffmpeg_args(self) -> list[str]:
        return [
            "-c:v",
            self.codec.value,
            "-crf",
            str(self.crf_value),
            "-pix_fmt",
            self.pixel_format.value,
            "-r",
            str(self.frame_rate),
            "-s",
            f"{self.width}x{self.height}",
        ]


__all__ = [
    "VideoCodec",
    "PixelFormat",
    "QualityPreset",
    "VideoOutputConfig",
]
