"""Unit coverage for automatic motion-quality evaluation."""

from modules.shared.src.animator.taxonomy_animator_vo import MotionKeyframeVO
from modules.shared.src.animator.utility_motion_quality import motion_quality_issues


def _keyframe(frame: int, x: float, y: float = 0.0) -> MotionKeyframeVO:
    return MotionKeyframeVO(frame=frame, x=x, y=y, opacity=1.0)


def test_quality_accepts_contiguous_settled_motion() -> None:
    keyframes = [_keyframe(0, 0.0), _keyframe(1, 8.0), _keyframe(2, 10.0)]
    assert motion_quality_issues(keyframes) == ()


def test_quality_reports_frame_gap_and_fast_terminal_velocity() -> None:
    keyframes = [_keyframe(0, 0.0), _keyframe(2, 1.0), _keyframe(3, 10.0)]
    issues = motion_quality_issues(keyframes)
    assert "motion frames are not contiguous" in issues
    assert "terminal velocity is too high for a clean settlement" in issues
