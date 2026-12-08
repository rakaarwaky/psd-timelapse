"""Scripting manifest value objects written by scripting and consumed downstream."""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass

from modules.shared.src.common.taxonomy_common_vo import Rect2D


@dataclass(frozen=True)
class LayerManifest:
    """Individual layer manifest entry within a ScriptingManifest."""

    id: str
    name: str
    bounds: Rect2D
    visible: bool = True
    sequence_folder: str = ""
    animation_type: str = ""
    motion: str = ""
    source_direction: str = ""
    visible_range: tuple[int, int] = (0, 0)
    duration: float = 0.0
    clip_duration: float = 0.0
    # str at the serialization boundary: LayerManifest is a frozen JSON-boundary
    # dataclass, so blend_mode serializes as its enum value string rather than
    # the BlendMode enum used by LayerVO (taxonomy_scripting_vo.py).
    blend_mode: str = "normal"
    mask_texture_path: str | None = None


@dataclass(frozen=True)
class ScriptingManifest:
    """Sequential layer timeline manifest produced by the Scripting module."""

    psd_path: str | None = None
    total_frames: int = 0
    fps: float = 30.0
    duration_seconds: float = 0.0
    layers: tuple[LayerManifest, ...] = ()

    def __init__(
        self,
        psd_path: str | None = None,
        total_frames: int = 0,
        fps: float = 30.0,
        duration_seconds: float = 0.0,
        layers: Iterable[LayerManifest] = (),
    ) -> None:
        object.__setattr__(self, "psd_path", psd_path)
        object.__setattr__(self, "total_frames", total_frames)
        object.__setattr__(self, "fps", fps)
        object.__setattr__(self, "duration_seconds", duration_seconds)
        object.__setattr__(self, "layers", tuple(layers))

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


__all__ = ["LayerManifest", "ScriptingManifest"]
