"""Goal: Layer property value objects — name, count, position, opacity."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Type, Dict, Optional


# ── Layer Name ──


@dataclass(frozen=True)
class LayerName:
    """Human-readable layer name value object."""

    value: str = "Layer"

    def __post_init__(self):
        if not self.value or not self.value.strip():
            object.__setattr__(self, "value", "Unnamed")

    @property
    def display_name(self) -> str:
        return self.value.strip()[:50]

    def __str__(self) -> str:
        return self.value

    def __eq__(self, other: object) -> bool:
        if isinstance(other, LayerName):
            return self.value == other.value
        return False

    def __hash__(self) -> int:
        return hash(self.value)


# ── Layer Count ──


@dataclass(frozen=True)
class LayerCount:
    """Number of layers in a composition."""

    count: int = 0

    def __post_init__(self):
        object.__setattr__(self, "count", max(0, self.count))

    @property
    def is_empty(self) -> bool:
        return self.count == 0

    @property
    def is_single(self) -> bool:
        return self.count == 1

    def __add__(self, other: "LayerCount") -> "LayerCount":
        return LayerCount(count=self.count + other.count)

    def __sub__(self, other: "LayerCount") -> "LayerCount":
        return LayerCount(count=max(0, self.count - other.count))


# ── Layer Position ──


@dataclass(frozen=True)
class LayerPosition:
    """Layer position in world space (pixels)."""

    x: float = 0.0
    y: float = 0.0

    @property
    def is_origin(self) -> bool:
        return self.x == 0.0 and self.y == 0.0

    def offset_by(self, dx: float, dy: float) -> "LayerPosition":
        return LayerPosition(x=self.x + dx, y=self.y + dy)

    def distance_to(self, other: "LayerPosition") -> float:
        return float(((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5)

    def to_dict(self) -> Dict[str, float]:
        return {"x": self.x, "y": self.y}

    @classmethod
    def from_dict(
        cls: Type["LayerPosition"], data: Dict[str, float]
    ) -> "LayerPosition":
        return cls(x=float(data.get("x", 0)), y=float(data.get("y", 0)))


# ── Layer Opacity ──


@dataclass(frozen=True)
class LayerOpacity:
    """Layer opacity value (0.0 = transparent, 1.0 = opaque)."""

    value: float = 1.0

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))

    @classmethod
    def full(cls) -> "LayerOpacity":
        return cls(value=1.0)

    @classmethod
    def transparent(cls) -> "LayerOpacity":
        return cls(value=0.0)

    @classmethod
    def from_percentage(cls, pct: float) -> "LayerOpacity":
        return cls(value=pct / 100.0)

    @property
    def percentage(self) -> float:
        return self.value * 100.0

    @property
    def is_transparent(self) -> bool:
        return self.value == 0.0

    @property
    def is_opaque(self) -> bool:
        return self.value >= 1.0

    def blend_with(self, other: "LayerOpacity", factor: float = 0.5) -> "LayerOpacity":
        blended = self.value * (1 - factor) + other.value * factor
        return LayerOpacity(value=blended)


# ── Layer Visibility ──


@dataclass(frozen=True)
class LayerVisibility:
    """Layer visibility state with optional opacity override."""

    is_visible: bool = True
    opacity_override: Optional[LayerOpacity] = None

    @property
    def effective_opacity(self) -> float:
        if self.opacity_override is not None:
            return self.opacity_override.value if self.is_visible else 0.0
        return 1.0 if self.is_visible else 0.0

    def hide(self) -> "LayerVisibility":
        return LayerVisibility(is_visible=False, opacity_override=self.opacity_override)

    def show(self) -> "LayerVisibility":
        return LayerVisibility(is_visible=True, opacity_override=self.opacity_override)

    def with_opacity(self, opacity: LayerOpacity) -> "LayerVisibility":
        return LayerVisibility(is_visible=self.is_visible, opacity_override=opacity)


# ── Layer Config ──


@dataclass(frozen=True)
class LayerConfig:
    """Default layer hierarchy configuration."""

    cursor_is_topmost: bool = True
    background_is_bottommost: bool = True


__all__ = [
    "LayerName",
    "LayerCount",
    "LayerPosition",
    "LayerOpacity",
    "LayerVisibility",
    "LayerConfig",
]
