# PURPOSE: Scripting value objects: NarrativeConfig

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

from .taxonomy_scripting_temperament_vo import AlgorithmicTemperament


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


# ── Simulation Mode ──


class SimulationMode(Enum):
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
    acts: List[Dict[str, object]] = field(default_factory=list)
    total_duration: float = 0.0
    layer_count: int = 0
    perspective: NarrativePerspective = NarrativePerspective.WIDE
    mode: SimulationMode = SimulationMode.BALANCED
    arc: str = "BUILDUP"
    temperament: "AlgorithmicTemperament" = field(default=None)
    focus_points: List[object] = field(default_factory=list)
    beats: List[object] = field(default_factory=list)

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


__all__ = [
    "NarrativePerspective",
    "SimulationMode",
    "NarrativeDecision",
    "PlanningContext",
    "SequencePlan",
    "TimelineValue",
    "TransitionValue",
    "RenderSegmentValue",
    "HistoryEntry",
    "DesignNarrative",
]
