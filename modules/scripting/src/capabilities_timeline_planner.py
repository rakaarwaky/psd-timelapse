"""
Module: plan_timeline.py

Tujuan:
    Classified layers → Ordered Timeline with duration estimates

Masalah:
    Layer reveal order is non-trivial; background-first, effects-last, with timing proportional to complexity

Solusi:
    Sequences layers by classification priority, assigns durations based on coverage ratio, and builds Timeline entity
"""

from __future__ import annotations

# Type alias for classifier function signature
from src.core._02_capabilities._01_scripting._02_planning.calculate_start_time import (
    calculate_start_time,
)
from src.core._02_capabilities._01_scripting._02_planning.get_duration_for_action import (
    get_duration_for_action,
)


def plan_timeline(
    layers: "list[LayerEntity]",
    classify_fn: "LayerClassifierProtocol",
    strategy: "SequencingStrategy" = None,
) -> "TimelineEntity":
    """
    Create an animation timeline for a list of layers.

    Background layers (ActionType.NONE) start at time 0.
    Other layers start after intro with their animations.
    """
    from ..scripting_protocol import (
        HOLD_DURATION,
        INTRO_DURATION,
        ActionHint,
        Duration,
        SequencingStrategy,
        TimelineEntity,
    )
    from ..scripting_protocol import (
        RevealStyle as ActionType,
    )
    from ..scripting_protocol import (
        TimelineAction as Action,
    )

    if strategy is None:
        strategy = SequencingStrategy.STAGGERED

    timeline = TimelineEntity()
    current_time = INTRO_DURATION
    last_action_type = None
    max_end_time = 0.0

    for layer in layers:
        classification = classify_fn(layer)
        action_type = classification.reveal_style
        has_hint = layer.action_hint != ActionHint.NONE

        # Background layers
        if action_type == ActionType.NONE:
            timeline.calculate_add_action(
                Action(
                    layer_id=layer.id,
                    reveal_style=ActionType.NONE,
                    start_time=0.0,
                    duration=0.0,
                    target_position=layer.center,
                )
            )
            continue

        # Alternation Strategy (no explicit hint)
        if (
            not has_hint
            and last_action_type == ActionType.BRUSH
            and action_type == ActionType.BRUSH
        ):
            action_type = ActionType.DRAG

        last_action_type = action_type
        duration = get_duration_for_action(action_type)
        start_time = calculate_start_time(strategy, current_time, INTRO_DURATION)

        if strategy != SequencingStrategy.PARALLEL:
            current_time += duration + HOLD_DURATION

        timeline.calculate_add_action(
            Action(
                layer_id=layer.id,
                reveal_style=action_type,
                start_time=start_time,
                duration=duration,
                target_position=layer.center,
            )
        )
        max_end_time = max(max_end_time, start_time + duration)

    # Prevent timeline truncation: duration must include the latest action end.
    final_duration = max(current_time, max_end_time)
    if final_duration <= 0:
        final_duration = INTRO_DURATION
    object.__setattr__(timeline, "duration", Duration(seconds=final_duration))

    return timeline
