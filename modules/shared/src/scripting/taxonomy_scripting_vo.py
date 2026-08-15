# PURPOSE: Scripting value objects: NarrativeConfig

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, StrEnum
from typing import Dict, List, Optional

from .taxonomy_scripting_temperament_vo import AlgorithmicTemperament
from .taxonomy_scripting_timeline_vo import RenderSegment, TimelineEntity
from .taxonomy_scripting_validation_vo import ValidationRule


# ── Narrative Perspective ──


class NarrativePerspective(Enum):
    """Camera perspective for narrative storytelling."""

    OVERHEAD = "overhead"
    CLOSEUP = "closeup"
    WIDE = "wide"
    MEDIUM = "medium"
    DETAIL = "detail"
    FOLLOW = "follow"
    CREATIVE = "creative"
    TECHNICAL = "technical"
    BUSINESS = "business"

    def describe(self) -> str:
        return self.value


# ── Simulation Mode ──


class FidelitySimulationMode(Enum):
    """Modes for simulation fidelity."""

    FAST = "fast"
    BALANCED = "balanced"
    CINEMATIC = "cinematic"


# ── Narrative Decision ──


@dataclass(frozen=True)
class NarrativeDecision:
    """A creative decision in the narrative."""

    decision_type: str
    layer_id: Optional[str] = None
    action: str = ""
    reason: str = ""
    confidence: float = 1.0
    alternatives: List[str] = field(default_factory=list)

    @property
    def is_confident(self) -> bool:
        return self.confidence > 0.7


# ── Planning Context ──


@dataclass(frozen=True)
class PlanningContext:
    """Context for narrative planning."""

    total_layers: int = 0
    estimated_duration: float = 0.0
    complexity: str = "medium"
    has_background: bool = False
    has_text: bool = False


# ── Sequence Plan ──


@dataclass(frozen=True)
class SequencePlan:
    """Planned sequence of actions."""

    actions: List[str] = field(default_factory=list)
    total_duration: float = 0.0
    transitions: List[str] = field(default_factory=list)
    id: str = ""
    created_at: datetime | None = None
    timeline: TimelineEntity | None = None
    render_segments: List[RenderSegment] = field(default_factory=list)
    validation_rules: List[ValidationRule] = field(default_factory=list)

    @property
    def action_count(self) -> int:
        return len(self.actions)


# ── Timeline Value ──


@dataclass(frozen=True)
class TimelineValue:
    """Timeline representation with narrative decisions."""

    duration: float = 0.0
    decisions: List[NarrativeDecision] = field(default_factory=list)
    perspective: NarrativePerspective = NarrativePerspective.WIDE


# ── Transition Value ──


@dataclass(frozen=True)
class TransitionValue:
    """Transition between scenes or actions."""

    type: str = "cut"
    duration: float = 0.5
    easing: str = "ease_in_out"


# ── Render Segment Value ──


@dataclass(frozen=True)
class RenderSegmentValue:
    """A segment of rendering with narrative context."""

    start_frame: int = 0
    end_frame: int = 0
    segment_type: str = "normal"
    narrative_notes: Optional[str] = None


# ── History Entry ──


@dataclass(frozen=True)
class HistoryEntry:
    """History of narrative changes."""

    timestamp: float = 0.0
    action: str = ""
    details: Dict[str, object] = field(default_factory=dict)


# ── Design Narrative ──


@dataclass(frozen=True)
class DesignNarrative:
    """
    Complete narrative model for timelapse generation.
    Combines temperament, decisions, and sequence planning.
    """

    title: str = "Untitled"
    temperament_style: str = "balanced"
    acts: List[Dict[str, str]] = field(default_factory=list)
    total_duration: float = 0.0
    layer_count: int = 0
    perspective: NarrativePerspective = NarrativePerspective.WIDE
    mode: FidelitySimulationMode = FidelitySimulationMode.BALANCED
    arc: str = "BUILDUP"
    temperament: Optional["AlgorithmicTemperament"] = field(default=None)
    focus_points: List[str] = field(default_factory=list)
    beats: List[str] = field(default_factory=list)
    
    # Missing fields needed by capabilities_narrative_pipeline
    simulation_mode: Optional[SimulationMode] = None
    chapter_count: int = 0
    total_duration_seconds: float = 0.0
    tags: List[str] = field(default_factory=list)
    description: str = ""
    author: str = ""

    def __post_init__(self):
        if self.temperament is None:
            from modules.shared.src.scripting.taxonomy_scripting_temperament_vo import (
                TemperamentStyle,
            )

            object.__setattr__(
                self,
                "temperament",
                AlgorithmicTemperament(style=TemperamentStyle.METHODICAL),
            )

    @property
    def act_count(self) -> int:
        return len(self.acts)

    @property
    def avg_act_duration(self) -> float:
        if self.act_count == 0:
            return 0.0
        return self.total_duration / self.act_count


class SimulationMode(StrEnum):
    LINEAR_TIMELAPSE = "linear_timelapse"
    METHODICAL_CONSTRUCTION = "methodical_construction"
    CHAOTIC_EXPLORATION = "chaotic_exploration"
    DRAMATIC_REVEAL = "dramatic_reveal"
    ORGANIC_SESSION = "organic_session"

    def describe(self) -> str:
        return self.value.replace("_", " ")


class RevealStyle(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    FADE = "fade"
    NONE = "none"


class EasingFunction(StrEnum):
    EASE_IN_OUT = "ease_in_out"
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"


class SequencingStrategy(StrEnum):
    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


@dataclass
class AnimationPlan:
    motion_paths: dict = field(default_factory=dict)
    duration: object = None


__all__ = [
    "NarrativePerspective",
    "FidelitySimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
    "SimulationMode",
    "RevealStyle",
    "EasingFunction",
    "SequencingStrategy",
    "AnimationPlan",
]
