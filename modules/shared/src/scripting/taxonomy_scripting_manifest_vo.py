# PURPOSE: Scripting manifest value objects representing outputs.

from dataclasses import dataclass, field
from typing import Optional

from .taxonomy_scripting_constant import DEFAULT_FPS


@dataclass
class LayerManifest:
    id: str
    name: str
    sequence_folder: str = ""
    animation_type: str = ""
    motion: str = ""  # "horizontal" | "vertical" | "diagonal" — FR 1.4, BRUSH & DRAG
    source_direction: str = ""  # "top"|"bottom"|"left"|"right" | diagonal corners — BRUSH & DRAG
    visible_range: tuple = (0, 0)
    duration: float = 0.0  # reveal duration in seconds
    clip_duration: float = 0.0  # post-reveal silhouette clip duration in seconds


@dataclass
class CompositorManifest:
    psd_path: Optional[str] = None
    total_frames: int = 0
    fps: float = DEFAULT_FPS
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict
        return json.dumps(asdict(self), indent=2)


@dataclass
class ProjectManifest:
    project_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    layers: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


__all__ = [
    "LayerManifest",
    "CompositorManifest",
    "ProjectManifest",
]
