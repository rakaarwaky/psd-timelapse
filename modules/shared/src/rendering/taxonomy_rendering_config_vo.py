# PURPOSE: Rendering configuration value objects

from dataclasses import dataclass

from .taxonomy_rendering_constant import (
    VIDEO_CODEC_H264,
    VIDEO_CODEC_H265,
    PIXEL_FORMAT_YUV420P,
    QUALITY_PRESET_HIGH,
)


# ── Video Output Config ──


@dataclass(frozen=True)
class VideoOutputConfig:
    """Complete video encoding configuration."""

    width: int = 1920
    height: int = 1080
    frame_rate: int = 30
    codec: str = VIDEO_CODEC_H264
    quality: int = QUALITY_PRESET_HIGH
    pixel_format: str = PIXEL_FORMAT_YUV420P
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
        return self.quality

    def to_ffmpeg_args(self) -> list[str]:
        return [
            "-c:v",
            self.codec,
            "-crf",
            str(self.crf_value),
            "-pix_fmt",
            self.pixel_format,
            "-r",
            str(self.frame_rate),
            "-s",
            f"{self.width}x{self.height}",
        ]


__all__ = [
    "VideoOutputConfig",
]
