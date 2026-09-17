"""Benchmark CapabilitiesTimelineCalculator duration helpers."""

from modules.scripting.src.capabilities_timeline_calculator import (
    CapabilitiesTimelineCalculator,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import RevealStyleVO


def test_bench_calculate_duration_brush(benchmark):
    """Resolve BRUSH duration for one layer."""
    benchmark(CapabilitiesTimelineCalculator.calculate_duration, RevealStyleVO.BRUSH)


def test_bench_calculate_duration_drag(benchmark):
    """Resolve DRAG duration for one layer."""
    benchmark(CapabilitiesTimelineCalculator.calculate_duration, RevealStyleVO.DRAG)


def test_bench_calculate_clip_duration(benchmark):
    """Resolve post-reveal clip duration for an animated layer."""
    benchmark(
        CapabilitiesTimelineCalculator.calculate_clip_duration, RevealStyleVO.BRUSH
    )
