"""Scripting manifest value objects written by scripting and consumed downstream."""

from dataclasses import dataclass, field

from modules.shared.src.common.taxonomy_common_vo import Rect2D


@dataclass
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


@dataclass
class ScriptingManifest:
    """Sequential layer timeline manifest produced by the Scripting module."""

    psd_path: str | None = None
    total_frames: int = 0
    fps: float = 30.0
    duration_seconds: float = 0.0
    layers: list[LayerManifest] = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict

        return json.dumps(asdict(self), indent=2)


__all__ = ["LayerManifest", "ScriptingManifest"]
