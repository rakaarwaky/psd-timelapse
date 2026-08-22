"""Unit tests for geometry-aware Animator path capabilities."""

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.shared.src.animator.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import FrameNumber, Rect2D
from modules.shared.src.common.taxonomy_common_vo import Rect2D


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
