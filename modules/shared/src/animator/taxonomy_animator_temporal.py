# PURPOSE: Temporal-enforcement domain types (taxonomy layer).

from dataclasses import dataclass, field

from .taxonomy_animator_enums import TemporalViolationType


class Action:
    """Base marker for animation actions."""


@dataclass
class TemporalEvent:
    frame_number: int = 0
    cause_event_id: object = None
    effect_ids: list = field(default_factory=list)
    event_type: str = ""


@dataclass
class TemporalEnforcerState:
    event_log: list = field(default_factory=list)
    current_frame: int = 0
    causality_violations: list = field(default_factory=list)
