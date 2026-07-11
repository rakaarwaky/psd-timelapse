# PURPOSE: Scripting manifest value objects representing outputs.

from dataclasses import dataclass, field

@dataclass
class LayerManifest:
    id: object
    name: object
    sequence_folder: str = ""
    animation_type: object = None
    visible_range: tuple = (0, 0)


@dataclass
class CompositorManifest:
    total_frames: int = 0
    fps: float = 24.0
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict
        return json.dumps(asdict(self))


@dataclass
class ProjectManifest:
    project_id: object = None
    created_at: object = None
    updated_at: object = None
    layers: list = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


__all__ = [
    "LayerManifest",
    "CompositorManifest",
    "ProjectManifest",
]
