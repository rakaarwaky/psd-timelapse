"""
Module: animate_brush.py

Tujuan:
    Layer + BrushPath → Per-frame mask reveal progress

Masalah:
    Brush animation requires progressive mask sampling that follows the path

Solusi:
    Computes per-frame mask_progress values from brush path, applies pressure curve for natural reveal
"""

import random

from src.core._02_capabilities._02_animator._04_logic.calculate_brush_size import (
    calculate_brush_size,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushTool,
    EasingCurve,
    EasingType,
    LayerAnimState,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def animate_brush(
    state: LayerAnimState,
    progress: float,
    brush_tool: BrushTool | None = None,
    easing: EasingCurve | None = None,
) -> None:
    """Execute Brush Animation Strategy.
    Target Size: < 30 lines.
    """
    # Trending 2024-2025 Easings (Social Media style)
    trending_easings = [
        EasingType.EASE_OUT_EXPO,  # SPEED_RAMP
        EasingType.EASE_OUT_SINE,  # WHIP_PAN
        EasingType.EASE_IN_OUT_SINE,  # GRAVITY_FALL
        EasingType.EASE_IN_OUT_CUBIC,  # EXPLO_BURST
        EasingType.EASE_IN_QUART,  # CINEMATIC_RAMP
        EasingType.EASE_OUT_CUBIC,  # REVERSE_RAMP
    ]

    state.reveal_progress = progress
    state.opacity = 1.0
    state.velocity = Vector2(0, 0)

    # 1. Initialize Brush Size
    # Use Logic Module
    if brush_tool:
        state.brush_size = brush_tool.size_px
    elif state.brush_size <= 0:
        state.brush_size = calculate_brush_size(state.bounds, override_size=0.0)

    # 2. Select Easing: Use provided easing from Action, or fallback to random
    if easing:
        easing_curve = easing
    else:
        # Legacy behavior: deterministic random easing
        seed = hash(
            (state.bounds.x, state.bounds.y, state.bounds.width, state.bounds.height)
        )
        rng = random.Random(seed)
        random_type = rng.choice(trending_easings)
        easing_curve = EasingCurve(
            name=random_type.value,
            curve_type=random_type.value,
            parameters={"overshoot": 0.0},
        )

    # 3. Apply Easing to Progress (Time)
    eased_progress = easing_curve.apply(progress)

    # Update reveal progress for Masking (so paint reveals with same timing as cursor)
    # Ensure strict clamping to [0.0, 1.0] to avoid floating point cursor artifacts
    state.reveal_progress = max(0.0, min(1.0, eased_progress))

    # Force complete if input progress is complete
    if progress >= 1.0:
        state.reveal_progress = 1.0

    # 4. Generate Path (once, cached on state)
    if state.path is None:
        from src.core._02_capabilities._02_animator._02_motion.generate_brush_path import (
            generate_brush_path,  # noqa: PLC0415
        )

        state.path = generate_brush_path(state.bounds, brush_size=state.brush_size)

    # 5. Calculate Position (Space)
    # Use Logic Module to get position on path (Trajectory)
    # Strategy only controls 't' (Time)
    from src.core._02_capabilities._02_animator._04_logic.interpolate_path import (
        interpolate_path,  # noqa: PLC0415
    )

    state.brush_position = interpolate_path(state.path, eased_progress)
