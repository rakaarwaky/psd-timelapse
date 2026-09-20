"""Automatic motion-quality checks applied before a manifest is accepted."""

import itertools
import math
from collections.abc import Sequence

from modules.shared.src.animator.taxonomy_animator_vo import MotionKeyframeVO


def motion_quality_issues(keyframes: Sequence[MotionKeyframeVO]) -> tuple[str, ...]:
    """Report continuity, finite-value, and settlement defects deterministically."""
    if not keyframes:
        return ()
    issues: list[str] = []
    if any(
        not all(math.isfinite(value) for value in (item.x, item.y, item.opacity))
        for item in keyframes
    ):
        issues.append("motion contains non-finite values")
    if any(
        current.frame != previous.frame + 1
        for previous, current in itertools.pairwise(keyframes)
    ):
        issues.append("motion frames are not contiguous")

    speeds = [
        math.hypot(current.x - previous.x, current.y - previous.y)
        for previous, current in itertools.pairwise(keyframes)
    ]
    if len(speeds) >= 2:
        peak = max(speeds)
        # A professional settle must finish substantially slower than travel.
        if peak > 1e-6 and speeds[-1] > peak * 0.35:
            issues.append("terminal velocity is too high for a clean settlement")
        accelerations = [
            abs(current - previous)
            for previous, current in itertools.pairwise(speeds)
        ]
        if accelerations and peak > 1e-6 and max(accelerations) > peak * 1.25:
            issues.append("motion acceleration contains a visible discontinuity")
    return tuple(issues)


__all__ = ["motion_quality_issues"]
