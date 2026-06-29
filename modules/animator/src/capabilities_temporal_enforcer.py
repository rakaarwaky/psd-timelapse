"""
Module: temporal_enforcer.py

Tujuan:
    Enforce temporal integrity and logical sequencing for animation events.
    Moved from taxonomy layer to adhere to Taxonomy Lean Rule.
"""

import time
from typing import List

from src.core._01_taxonomy._01_value_objects._00_primitives.causality import (
    TemporalEnforcerState,
    TemporalEvent,
    TemporalViolationType,
)


def create_temporal_enforcer_state() -> TemporalEnforcerState:
    """Create a new state for temporal causality enforcement"""
    return TemporalEnforcerState(
        event_log=[],
        current_frame=0,
        causality_violations=[],
    )


def record_event(state: TemporalEnforcerState, event: TemporalEvent) -> bool:
    """
    Record an event if it doesn't violate causality

    Args:
        state: The current temporal enforcer state
        event: TemporalEvent to record

    Returns:
        bool: True if event was recorded, False if violated causality
    """
    # Check frame dependency
    if event.frame_number != state.current_frame + 1:
        _log_violation(
            state,
            TemporalViolationType.FRAME_SKIP,
            f"Frame {event.frame_number} not sequential after {state.current_frame}",
        )
        return False

    # Check cause exists if specified
    if event.cause_event_id:
        cause_exists = any(
            e
            for e in state.event_log
            if e.effect_ids and event.cause_event_id in e.effect_ids
        )
        if not cause_exists:
            _log_violation(
                state,
                TemporalViolationType.EFFECT_BEFORE_CAUSE,
                f"Effect references non-existent cause: {event.cause_event_id}",
            )
            return False

    # Check for circular dependencies
    if _detect_circular_dependency(state, event):
        _log_violation(
            state,
            TemporalViolationType.CIRCULAR_DEPENDENCY,
            f"Circular dependency detected with event: {event.event_type}",
        )
        return False

    # Event is valid
    state.event_log.append(event)
    state.current_frame = event.frame_number
    return True


def get_frame_dependencies(
    state: TemporalEnforcerState, frame_num: int
) -> List[TemporalEvent]:
    """Get all events that frame depends on"""
    if frame_num <= 0:
        return []

    dependencies = []
    for event in state.event_log:
        if event.frame_number < frame_num and event.effect_ids:
            # This event might have effects in future frames
            dependencies.append(event)

    return dependencies


def _detect_circular_dependency(
    state: TemporalEnforcerState, new_event: TemporalEvent
) -> bool:
    """Detect if adding this event creates a circular dependency"""
    # Simplified check - in practice would need full graph traversal
    if not new_event.cause_event_id:
        return False

    # Check if this event's cause somehow depends on this event
    for existing_event in state.event_log:
        if existing_event.cause_event_id == str(id(new_event)) or (
            new_event.effect_ids
            and str(id(existing_event)) in new_event.effect_ids
            and existing_event.cause_event_id == str(id(new_event))
        ):
            return True

    return False


def _log_violation(
    state: TemporalEnforcerState, violation_type: TemporalViolationType, message: str
):
    """Log a causality violation"""
    violation = {
        "type": violation_type.value,
        "message": message,
        "frame": state.current_frame,
        "timestamp": time.time(),
    }
    state.causality_violations.append(violation)
