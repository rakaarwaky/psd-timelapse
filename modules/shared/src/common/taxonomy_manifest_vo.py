"""Cross-feature manifest value objects shared by scripting, compositor, and animator."""

from dataclasses import dataclass, field


@dataclass
class CompositorManifest:
    psd_path: str | None = None
    total_frames: int = 0
    fps: float = 30.0
    duration_seconds: float = 0.0
    layers: list = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict

        return json.dumps(asdict(self), indent=2)


__all__ = ["CompositorManifest"]
