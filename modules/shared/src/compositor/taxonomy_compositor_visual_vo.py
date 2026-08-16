# PURPOSE: Visual value objects: ColorMode, Resolution

from dataclasses import dataclass
from enum import Enum
from typing import Tuple

# Cross-domain imports (from Common domain)
from ..common.taxonomy_common_vo import ColorTuple, ColorMode


class BlendMode(Enum):
    """Photoshop blend modes."""

    NORMAL = "normal"
    DISSOLVE = "dissolve"
    DARKEN = "darken"
    MULTIPLY = "multiply"
    COLOR_BURN = "color_burn"
    LINEAR_BURN = "linear_burn"
    LIGHTEN = "lighten"
    SCREEN = "screen"
    COLOR_DODGE = "color_dodge"
    LINEAR_DODGE = "linear_dodge"
    OVERLAY = "overlay"
    SOFT_LIGHT = "soft_light"
    HARD_LIGHT = "hard_light"
    VIVID_LIGHT = "vivid_light"
    DIFFERENCE = "difference"
    EXCLUSION = "exclusion"
    HUE = "hue"
    SATURATION = "saturation"
    COLOR = "color"
    LUMINOSITY = "luminosity"

    @property
    def is_darken_mode(self) -> bool:
        return self in (
            BlendMode.DARKEN,
            BlendMode.MULTIPLY,
            BlendMode.COLOR_BURN,
            BlendMode.LINEAR_BURN,
        )

    @property
    def is_lighten_mode(self) -> bool:
        return self in (
            BlendMode.LIGHTEN,
            BlendMode.SCREEN,
            BlendMode.COLOR_DODGE,
            BlendMode.LINEAR_DODGE,
        )


@dataclass(frozen=True)
class BorderValue:
    """Border configuration for visual elements."""

    width: int = 0
    color: ColorTuple = ColorTuple()
    style: str = "solid"

    @property
    def is_visible(self) -> bool:
        return self.width > 0 and self.color.a > 0


@dataclass(frozen=True)
class FrameBuffer:
    """Metadata for one compositor frame buffer."""

    width: int
    height: int
    frame_index: int
    layer_count: int


@dataclass(frozen=True)
class ImageData:
    """Image data wrapper."""

    width: int
    height: int
    channels: int = 4
    color_mode: ColorMode = ColorMode.RGBA

    @property
    def pixel_count(self) -> int:
        return self.width * self.height


class RenderPass(Enum):
    """Render pass types."""

    BASE = "base"
    BLEND = "blend"
    CURSOR = "cursor"
    UI = "ui"
    FINAL = "final"


class ResolutionManager:
    """Utility for resolution conversions."""

    @staticmethod
    def scale_dimensions(width: int, height: int, factor: float) -> Tuple[int, int]:
        return (int(width * factor), int(height * factor))


@dataclass(frozen=True)
class MotionBlur:
    """Motion blur configuration."""

    enabled: bool = False
    samples: int = 8
    shutter_angle: float = 180.0


@dataclass(frozen=True)
class StaticOverlay:
    """Static UI overlay configuration."""

    enabled: bool = False
    opacity: float = 1.0
    position: str = "center"


@dataclass(frozen=True)
class UITheme:
    """UI theme configuration."""

    name: str = "dark"
    background: ColorTuple = ColorTuple(30, 30, 30, 255)
    foreground: ColorTuple = ColorTuple(240, 240, 240, 255)
    accent: ColorTuple = ColorTuple(0, 120, 215, 255)


class VisibilityStateValue(Enum):
    """Visibility states."""

    HIDDEN = "hidden"
    VISIBLE = "visible"
    TRANSITIONING = "transitioning"


class ZOrder(Enum):
    """Z-ordering for layers."""

    BACK = "back"
    MIDDLE = "middle"
    TOP = "top"
    TOPMOST = "topmost"


__all__ = [
    "BlendMode",
    "BorderValue",
    "FrameBuffer",
    "ImageData",
    "RenderPass",
    "ResolutionManager",
    "MotionBlur",
    "StaticOverlay",
    "UITheme",
    "VisibilityStateValue",
    "ZOrder",
]
