"""Unit tests for active CapabilitiesTimelineCalculator decisions."""

from modules.scripting.src.capabilities_timeline_calculator import (
    CapabilitiesTimelineCalculator,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import RevealStyleVO


def test_timeline_calculator_calculates_brush_duration():
    """Test that brush layers get the constant brush duration."""
    duration = CapabilitiesTimelineCalculator.calculate_duration(RevealStyleVO.BRUSH)
    assert duration.seconds == 2.5


def test_timeline_calculator_calculates_drag_duration():
    """Test that drag layers get the constant drag duration."""
    duration = CapabilitiesTimelineCalculator.calculate_duration(RevealStyleVO.DRAG)
    assert duration.seconds == 3.0


def test_timeline_calculator_calculates_none_duration():
    """Test that background layers get zero duration."""
    duration = CapabilitiesTimelineCalculator.calculate_duration(RevealStyleVO.NONE)
    assert duration.seconds == 0.0


def test_timeline_calculator_calculates_clip_duration():
    """Test that animated layers receive a clip mask padding."""
    clip_duration = CapabilitiesTimelineCalculator.calculate_clip_duration(
        RevealStyleVO.BRUSH
    )
    assert clip_duration.seconds == 0.5
