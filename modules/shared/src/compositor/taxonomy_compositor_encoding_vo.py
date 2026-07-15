"""Value objects for encoding configuration (moved from infrastructure)."""

from dataclasses import dataclass
from enum import Enum


class QualityPreset(str, Enum):
    """Video encoding quality presets."""
    LOSSLESS = "lossless"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class VideoCodec(str, Enum):
    """Supported video codecs."""
    H264 = "libx264"
    H265 = "libx265"
    VP9 = "libvpx-vp9"
    AV1 = "libaom-av1"


@dataclass(frozen=True)
class EncodingConfig:
    """Configuration for video encoding."""
    codec: VideoCodec = VideoCodec.H264
    crf: int = 23
    preset: QualityPreset = QualityPreset.MEDIUM
    pixel_format: str = "yuv420p"
