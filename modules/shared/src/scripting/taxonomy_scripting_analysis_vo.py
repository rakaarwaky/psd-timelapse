"""
Purpose: Value objects for layer complexity analysis — ComplexityMetrics and ComplexityScore.
"""

from dataclasses import dataclass, field
from typing import List

from modules.shared.src.common.taxonomy_common_vo import CountVO
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Layer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import Orientation


@dataclass(frozen=True)
class ComplexityMetrics:
    bound_area: float = 0.0


@dataclass(frozen=True)
class ComplexityScore:
    value: float = 0.0
    metrics: ComplexityMetrics = field(default_factory=ComplexityMetrics)

    def __post_init__(self):
        object.__setattr__(self, "value", max(0.0, min(1.0, self.value)))


@dataclass(frozen=True)
class ClassifiedLayer:
    layer: Layer
    category: str = ""
    reveal_style: RevealStyleVO = RevealStyleVO.FADE
    complexity: ComplexityScore = field(default_factory=lambda: ComplexityScore())


@dataclass(frozen=True)
class EmotionalBeat:
    timing_offset: float = 0.0
    intensity: float = 0.5


@dataclass(frozen=True)
class CameraKeyframe:
    frame: int = 0
    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0
    easing: str = "ease_in_out"


@dataclass(frozen=True)
class CameraPlan:
    keyframes: List[CameraKeyframe] = field(default_factory=list)
    transition_type: str = "smooth"


@dataclass
class LayerAnalysis:
    layer_id: str
    orientation: Orientation
    duration: float
    area_ratio: float = 0.0
    complexity: float = 0.0


@dataclass
class ClassificationResult:
    category: str
    reveal_style: RevealStyleVO
    reason: str = ""
    motion: str = ""  # "horizontal" | "vertical" — FR 1.4 Animation Motion (brush & drag)
    source_direction: str = "top"  # "top"|"left"|"right"|"bottom" — BRUSH & DRAG


@dataclass
class HierarchyResult:
    total_layers: int = 0
    root_layers: int = 0
    child_layers: int = 0
    max_depth: CountVO = field(default_factory=CountVO)


__all__ = [
    "ComplexityMetrics",
    "ComplexityScore",
    "ClassifiedLayer",
    "EmotionalBeat",
    "CameraKeyframe",
    "CameraPlan",
    "LayerAnalysis",
    "ClassificationResult",
    "HierarchyResult",
]
