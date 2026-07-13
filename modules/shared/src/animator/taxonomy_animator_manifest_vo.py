# PURPOSE: Animator manifest value objects representing outputs.

from dataclasses import dataclass, field
from typing import Dict, List
from modules.shared.src.common.taxonomy_base_vo import CameraKeyframe


@dataclass(frozen=True)
class MotionKeyframeVO:
    """Position and opacity keyframe for layer motion generation."""

    frame: int
    x: float
    y: float
    opacity: float


@dataclass(frozen=True)
class BrushKeyframeVO:
    """Brush parameters keyframe for pixel reveal animation."""

    frame: int
    pressure: float
    size: float
    opacity: float


@dataclass(frozen=True)
class DragKeyframeVO:
    """Offset/position keyframe for layer drag animation."""

    frame: int
    x: float
    y: float


@dataclass(frozen=True)
class AnimatorLayerManifestVO:
    """Group of animation keyframes associated with a specific layer."""

    layer_id: str
    motion_keyframes: List[MotionKeyframeVO] = field(default_factory=list)
    brush_keyframes: List[BrushKeyframeVO] = field(default_factory=list)
    drag_keyframes: List[DragKeyframeVO] = field(default_factory=list)


@dataclass(frozen=True)
class AnimatorManifestVO:
    """Root manifest combining overall animation configurations, layers, and camera."""

    total_frames: int
    fps: float
    duration_seconds: float
    layers: Dict[str, AnimatorLayerManifestVO] = field(default_factory=dict)
    camera_keyframes: List[CameraKeyframe] = field(default_factory=list)

    def to_json(self) -> str:
        import json
        from dataclasses import asdict
        return json.dumps(asdict(self), indent=2)
