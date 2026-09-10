"""Benchmark the drag path generator across source directions."""

import pytest

from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.shared.src.animator.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
    SourceDirectionVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D

_BOUNDS = Rect2D(x=300.0, y=400.0, width=200.0, height=100.0)
_RANGE = FrameRangeVO(start=FrameNumber(0), end=FrameNumber(90))


@pytest.mark.parametrize("direction", ["left", "top", "bottom-right"])
def test_bench_generate_drag_path(benchmark, direction: str):
    benchmark(
        DragPathAnimator.generate_drag_path,
        SourceDirectionVO(direction),
        _BOUNDS,
        _RANGE,
    )
