# PURPOSE: Scripting timeline planning and actions.

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

from .taxonomy_scripting_psd_vo import RevealStyleVO, SegmentIdVO, DirectionVO


class BrushPathType(StrEnum):
    STRAIGHT = "straight"
    CURVED = "curved"
    ARC = "arc"


class CameraType(StrEnum):
    FREE = "free"
    ORBIT = "orbit"
    DOLLY = "dolly"


@dataclass
class TimelineEntity:
    timeline_id: str = ""
    duration: float = 0.0
    frame_rate: float = 24.0
    world_id: str = ""
    actions: list = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        if not self.actions:
            return 0.0
        return max(
            (
                a.start_time + a.duration + getattr(a, "clip_duration", 0.0)
                for a in self.actions
            ),
            default=0.0,
        )

    def calculate_add_action(self, action: "TimelineAction") -> None:
        self.actions.append(action)


@dataclass
class TimelineAction:
    layer_id: str
    start_time: float
    duration: float
    reveal_style: RevealStyleVO
    target_position: Optional[tuple] = None
    motion: str = ""  # "horizontal" | "vertical" — FR 1.4, BRUSH & DRAG
    source_direction: str = ""  # "top"|"bottom"|"left"|"right" | diagonal corners — BRUSH & DRAG
    clip_duration: float = 0.0  # post-reveal silhouette clip phase in seconds


@dataclass
class ViewportEntity:
    id: str = ""
    width: int = 1920
    height: int = 1080


@dataclass
class CameraAction:
    target_id: str
    action_type: str = "move"
    duration: float = 0.0
    easing: str = "ease_in_out"
    metadata: dict = field(default_factory=dict)


@dataclass
class MotionPath:
    keyframes: list = field(default_factory=list)


@dataclass
class RenderSegment:
    segment_id: SegmentIdVO
    start_frame: int
    end_frame: int
    active_layers: list = field(default_factory=list)
    complexity_score: float = 1.0
    estimated_render_time: float = 0.0
    memory_estimate_mb: float = 0.0
    tags: list = field(default_factory=list)

    def is_complex(self) -> bool:
        return self.complexity_score > 0.8


@dataclass
class SmartAction:
    layer_id: str
    reveal_style: RevealStyleVO
    start_time: float
    duration: float
    target_position: Optional[tuple] = None
    path_direction: Optional[DirectionVO] = None
    analysis: dict = field(default_factory=dict)
    brush_path_type: Optional[BrushPathType] = None


__all__ = [
    "BrushPathType",
    "CameraType",
    "TimelineEntity",
    "TimelineAction",
    "ViewportEntity",
    "CameraAction",
    "MotionPath",
    "RenderSegment",
    "SmartAction",
]
