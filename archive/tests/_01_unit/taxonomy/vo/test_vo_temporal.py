"""
Tujuan:
    Provide unit tests for Temporal Value Objects using real Taxonomy models.
Masalah:
    Timing drift and interpolation errors can ruin video synchronization.
Solusi:
    Implement comprehensive tests for Duration, FrameRate, and Easing functions.
"""

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    Duration,
    EasingCurve,
    EasingType,
    FrameRate,
)


class TestDuration:
    def test_creation_clamping(self):
        d = Duration(10.5)
        assert d.seconds == 10.5
        assert d.milliseconds == 10500.0

        with pytest.raises(ValueError):
            Duration(-1.0)

    def test_from_ms_frames(self):
        assert Duration.from_ms(1000) == Duration(1.0)
        assert Duration.from_frames(30, 30) == Duration(1.0)

    def test_frame_calculations(self):
        d = Duration(1.0)
        assert d.frames_30fps == 30
        assert d.frames_60fps == 60
        assert d.calculate_frames_at(24) == 24

    def test_arithmetic(self):
        d1 = Duration(1.0)
        d2 = Duration(2.0)
        assert (d1 + d2) == Duration(3.0)
        assert (d2 - d1) == Duration(1.0)
        assert (d1 * 5) == Duration(5.0)
        assert (d2 / 2) == Duration(1.0)

    def test_serialization(self):
        d = Duration(0.5)
        data = d.to_dict()
        assert data["seconds"] == 0.5
        assert Duration.from_dict(data) == d


class TestFrameRate:
    def test_presets(self):
        assert FrameRate.FILM.fps == 24
        assert FrameRate.NTSC.fps == 30

    def test_durations(self):
        fr = FrameRate(30)
        assert fr.frame_duration == pytest.approx(1 / 30)
        assert fr.frame_duration_ms == pytest.approx(1000 / 30)

    def test_conversions(self):
        fr = FrameRate(24)
        assert fr.calculate_frames_for_duration(2.0) == 48
        assert fr.duration_for_frames(24) == 1.0

    def test_formatting(self):
        assert FrameRate(60).format() == "60 fps"
        assert int(FrameRate(30)) == 30


class TestEasing:
    @pytest.mark.parametrize(
        "easing_type, t, expected",
        [
            (EasingType.LINEAR, 0.5, 0.5),
            (EasingType.EASE_IN_QUAD, 0.5, 0.25),
            (EasingType.EASE_OUT_QUAD, 0.5, 0.75),
            (EasingType.EASE_IN_CUBIC, 0.1, 0.001),
        ],
    )
    def test_easing_math(self, easing_type, t, expected):
        assert easing_type.apply(t) == pytest.approx(expected)

    def test_easing_curve_wrapper(self):
        curve = EasingCurve(name="test", curve_type="ease_in_quad")
        assert curve.apply(0.5) == 0.25
        assert "EasingCurve" in str(curve)

    def test_invalid_easing_fallback(self):
        curve = EasingCurve(name="bad", curve_type="not_exist")
        assert curve.apply(0.5) == 0.5  # Fallback to linear

    def test_bounce_math(self):
        # Just verify it doesn't crash and returns 1.0 at 1.0
        assert EasingType.EASE_OUT_BOUNCE.apply(1.0) == 1.0
        assert EasingType.EASE_IN_BOUNCE.apply(1.0) == 1.0
        assert EasingType.EASE_OUT_BOUNCE.apply(0.0) == 0.0
