"""
PSD layer data structure — shared Value Object used by infrastructure adapters.

This type represents the data shape of a single PSD layer (hierarchy, geometry,
visual properties). It is NOT infrastructure code — it is pure domain data that
infrastructure adapters consume and produce.
"""

from typing import Dict, List, Optional


# ─── Value Objects ────────────────────────────────────────────────────────────


class PsdLayerDataVO:
    """Immutable data container for a single PSD layer."""

    __slots__ = (
        "name",
        "layer_id",
        "is_visible",
        "left",
        "top",
        "width",
        "height",
        "content_left",
        "content_top",
        "content_width",
        "content_height",
        "oriented_major",
        "oriented_minor",
        "oriented_angle",
        "opacity",
        "blend_mode_key",
        "parent_id",
        "is_group",
        "child_layers",
        "metadata",
        "effects",
        "raw_reference",
    )

    def __init__(
        self,
        name: str,
        layer_id: str,
        is_visible: bool,
        left: int,
        top: int,
        width: int,
        height: int,
        opacity: int,
        blend_mode_key: str,
        parent_id: Optional[str] = None,
        is_group: bool = False,
        child_layers: Optional[List[str]] = None,
        metadata: Optional[Dict[str, object]] = None,
        effects: Optional[List[str]] = None,
        raw_reference: Optional[object] = None,
        content_left: int = 0,
        content_top: int = 0,
        content_width: int = 0,
        content_height: int = 0,
        oriented_major: float = 0.0,
        oriented_minor: float = 0.0,
        oriented_angle: float = 0.0,
    ):
        self.name = name
        self.layer_id = layer_id
        self.is_visible = is_visible
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.content_left = content_left
        self.content_top = content_top
        self.content_width = content_width
        self.content_height = content_height
        self.oriented_major = oriented_major
        self.oriented_minor = oriented_minor
        self.oriented_angle = oriented_angle
        self.opacity = opacity
        self.blend_mode_key = blend_mode_key
        self.parent_id = parent_id
        self.is_group = is_group
        self.child_layers = list(child_layers) if child_layers else []
        self.metadata = dict(metadata) if metadata else {}
        self.effects = list(effects) if effects else []
        self.raw_reference = raw_reference

    def __repr__(self) -> str:
        return (
            f"PsdLayerDataVO({self.name}, id={self.layer_id}, "
            f"visible={self.is_visible}, {self.width}x{self.height})"
        )


# ─── Public API ───────────────────────────────────────────────────────────────

__all__ = ["PsdLayerDataVO"]
