"""Unit tests for geometry-aware Animator path capabilities."""

import math

import pytest

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.taxonomy_animator_constant import REVEAL_FIRST_FRAME_OPACITY
from modules.animator.src.taxonomy_animator_error import BrushPathError
from modules.animator.src.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
    SourceDirectionVO,
)
from modules.shared.src.taxonomy_common_vo import Rect2D


def _frame_range() -> FrameRangeVO:
    return FrameRangeVO(start=FrameNumber(10), end=FrameNumber(20))


def test_drag_ends_at_psd_native_layer_center() -> None:
    bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
    motion, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("left"), bounds, _frame_range()
    )

    assert motion[0].x < bounds.x
    assert drag[-1].frame == 20
    assert drag[-1].x == 400.0
    assert drag[-1].y == 450.0


def test_drag_overshoots_then_settles_exactly_on_target() -> None:
    """AN-03: the final travel phase passes the target before exact settlement."""
    bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
    _, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("left"), bounds, _frame_range()
    )

    target_x = 400.0
    assert max(keyframe.x for keyframe in drag[:-1]) > target_x
    assert drag[-1].x == pytest.approx(target_x)
    assert drag[-1].y == pytest.approx(450.0)


def test_drag_supports_diagonal_source_direction() -> None:
    bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
    _, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("bottom-right"), bounds, _frame_range()
    )

    assert drag[0].x > bounds.x + bounds.width
    assert drag[0].y > bounds.y + bounds.height


def test_brush_sweeps_along_longest_axis_with_monotonic_pressure() -> None:
    bounds = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
    motion, brush = BrushPathAnimator.generate_brush_path(bounds, _frame_range())

    assert (motion[0].x, motion[0].y) == (100.0, 250.0)
    assert (motion[-1].x, motion[-1].y) == (600.0, 250.0)
    assert [item.pressure for item in brush] == sorted(item.pressure for item in brush)
    assert brush[0].pressure == 0.0
    assert brush[-1].pressure == 1.0


def test_drag_invalid_bounds_fall_back_to_linear_path() -> None:
    """FR-001 edge case: NaN/negative bounds sanitize into a linear path."""
    bounds = Rect2D(x=float("nan"), y=0.0, width=-5.0, height=10.0)
    motion, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("left"), bounds, _frame_range()
    )

    assert all(math.isfinite(k.x) and math.isfinite(k.y) for k in drag)
    assert all(math.isfinite(k.x) and math.isfinite(k.y) for k in motion)
    # linear fallback: no arc — midpoint y stays on the straight line
    assert drag[1].y == (drag[0].y + drag[-1].y) / 2


def test_brush_emits_lead_in_keyframe_one_frame_before_window() -> None:
    """A1/A2: the frame before the window holds the rest pose (zero pressure)."""
    bounds = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
    motion, brush = BrushPathAnimator.generate_brush_path(bounds, _frame_range())
    assert brush[0].frame == 9
    assert brush[0].pressure == 0.0
    assert motion[0].frame == 9
    # The lead-in holds the layer at rest (the sweep start), not the first
    # on-screen position.
    assert (motion[0].x, motion[0].y) == (100.0, 250.0)
    # The lead-in keyframe (frame 9) carries REVEAL_FIRST_FRAME_OPACITY so
    # the compositor's frame-1 sampling dims the first visible frame.
    assert motion[0].opacity == REVEAL_FIRST_FRAME_OPACITY
    # The very first on-screen frame is dimmed to REVEAL_FIRST_FRAME_OPACITY
    # so the brush reveal does not spawn-flash at full brightness.
    assert motion[1].frame == 10
    assert motion[1].opacity == REVEAL_FIRST_FRAME_OPACITY
    # Subsequent frames stay at full opacity.
    assert motion[2].opacity == 1.0


def test_drag_emits_lead_in_keyframe_one_frame_before_window() -> None:
    """A1/A2: the frame before the window holds the off-screen source pose."""
    bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
    motion, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("left"), bounds, _frame_range()
    )
    assert drag[0].frame == 9
    # Off-screen source x is left of the layer's left edge by the margin.
    margin = max(50.0, bounds.width)
    assert drag[0].x < bounds.x - margin + 1.0
    assert motion[0].frame == 9
    # The lead-in keyframe (frame 9) carries REVEAL_FIRST_FRAME_OPACITY so
    # the compositor's frame-1 sampling dims the first visible frame.
    assert motion[0].opacity == REVEAL_FIRST_FRAME_OPACITY
    # The first on-screen frame is dimmed to REVEAL_FIRST_FRAME_OPACITY so
    # the drag does not spawn-flash at full brightness.
    assert motion[1].frame == 10
    assert motion[1].opacity == REVEAL_FIRST_FRAME_OPACITY
    assert motion[2].opacity == 1.0


def test_brush_zero_dimension_bounds_raise_capability_error() -> None:
    """FR-002 error case: zero-dimension bounds cannot resolve a sweep axis."""
    with pytest.raises(BrushPathError, match="Unresolvable brush path"):
        BrushPathAnimator.generate_brush_path(
            Rect2D(x=0.0, y=0.0, width=0.0, height=0.0), _frame_range()
        )


def test_brush_non_finite_bounds_raise_capability_error() -> None:
    """FR-002 error case: non-finite bound values are rejected."""
    with pytest.raises(BrushPathError, match="non-finite"):
        BrushPathAnimator.generate_brush_path(
            Rect2D(x=float("nan"), y=0.0, width=10.0, height=10.0),
            _frame_range(),
        )


def test_brush_zero_span_frame_range_clamps_to_full_pressure() -> None:
    """DF-1: Zero-span reveal window must end fully revealed at 1.0 pressure.

    A lead-in keyframe is emitted one frame before the window (rest pose,
    zero pressure) so the first visible frame glides in instead of
    teleporting; the window frame itself clamps to full pressure.
    """
    bounds = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
    zero_span = FrameRangeVO(start=FrameNumber(15), end=FrameNumber(15))
    motion, brush = BrushPathAnimator.generate_brush_path(bounds, zero_span)

    assert len(brush) == 2
    assert brush[0].frame == 14
    assert brush[0].pressure == 0.0
    assert brush[1].frame == 15
    assert brush[1].pressure == 1.0
    assert (motion[1].x, motion[1].y) == (600.0, 250.0)


def test_drag_zero_span_frame_range_clamps_to_target_center() -> None:
    """DF-1: Zero-span drag window must settle exactly at PSD-native center.

    A lead-in keyframe is emitted one frame before the window (off-screen
    source pose) so the first visible frame glides in; the window frame
    settles at the target center.
    """
    bounds = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
    zero_span = FrameRangeVO(start=FrameNumber(15), end=FrameNumber(15))
    motion, drag = DragPathAnimator.generate_drag_path(
        SourceDirectionVO("left"), bounds, zero_span
    )

    assert len(drag) == 2
    assert drag[0].frame == 14
    assert drag[1].frame == 15
    assert drag[1].x == 400.0
    assert drag[1].y == 450.0
    assert (motion[1].x, motion[1].y) == (400.0, 450.0)
