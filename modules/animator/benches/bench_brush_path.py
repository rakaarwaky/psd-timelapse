"""Benchmark the brush path generator."""

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.shared.src.animator.taxonomy_animator_vo import (
    FrameNumber,
    FrameRangeVO,
)
from modules.shared.src.common.taxonomy_common_vo import Rect2D

_WIDE = Rect2D(x=100.0, y=200.0, width=500.0, height=100.0)
_RANGE = FrameRangeVO(start=FrameNumber(0), end=FrameNumber(75))


def test_bench_generate_brush_path(benchmark):
    benchmark(BrushPathAnimator.generate_brush_path, _WIDE, _RANGE)
