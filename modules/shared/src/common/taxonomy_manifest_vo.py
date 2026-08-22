"""Cross-feature manifest value objects shared by scripting, compositor, and animator."""

from dataclasses import dataclass, field

from modules.shared.src.common.taxonomy_common_vo import Rect2D


@dataclass
class LayerManifest:
    """Individual layer manifest entry within a CompositorManifest."""

    id: str
    name: str
    bounds: Rect2D
    visible: bool = True
    sequence_folder: str = ""
    animation_type: str = ""
    motion: str = ""
    source_direction: str = ""
    visible_range: tuple = (0, 0)
    duration: float = 0.0
    clip_duration: float = 0.0


@dataclass
class CompositorManifest:
    """Cross-feature manifest containing sequential layer timeline information."""

    psd_path: str | None = None
    total_frames: int = 0
    fps: float = 30.0
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict

        return json.dumps(asdict(self), indent=2)


__all__ = ["CompositorManifest", "LayerManifest"]
