"""Layer value object in common - generic layer representation shared across modules."""

from dataclasses import dataclass, field

from .taxonomy_base_vo import ZLayer
from .taxonomy_common_vo import BlendMode, Bounds, LayerId, Opacity


@dataclass(frozen=True)
class LayerVO:
    """Generic layer representation shared across all modules."""

    layer_id: LayerId
    name: str
    bounds: Bounds = field(default_factory=Bounds)
    opacity: Opacity = field(default_factory=Opacity)
    z_layer: ZLayer = ZLayer.MIDDLE
    blend_mode: BlendMode = BlendMode.NORMAL

    @property
    def is_visible(self) -> bool:
        """Check if layer is visible (opacity > 0)."""
        return self.opacity.value > 0

    @property
    def display_name(self) -> str:
        """Return the layer name, trimmed to 50 chars."""
        return self.name.strip()[:50] if self.name else ""


__all__ = ["LayerVO"]
