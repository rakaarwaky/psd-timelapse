"""Unit tests for the Animator reveal-window clamp.

A clip mask at least as long as the reveal window used to collapse the
window to its first frame, so the animated tail disappeared. The clip is
clamped to ``total_span - 1`` frames instead; the log-once warning lives
in the ``utility_animator_clip_warning`` module (stateless utility, the
latch is module-level there).
"""

import logging

import pytest

from modules.shared.src.animator.utility_animator_clip_warning import (
    warn_clip_clamped,
)
from modules.shared.src.animator.utility_animator_timeline import (
    compute_reveal_frame_range,
)


@pytest.fixture(autouse=True)
def _reset_log_once_latch() -> object:
    """Give every test a fresh log-once latch in the clip-warning utility."""
    import modules.shared.src.animator.utility_animator_clip_warning as clip_mod

    clip_mod._CLIP_CLAMP_WARNED = False
    yield
    clip_mod._CLIP_CLAMP_WARNED = False


def test_shorter_clip_mask_holds_only_its_own_tail() -> None:
    assert compute_reveal_frame_range(0, 100, 0.5, 30.0) == (0, 85, False)


def test_zero_clip_mask_reveals_the_whole_window() -> None:
    assert compute_reveal_frame_range(10, 40, 0.0, 30.0) == (10, 40, False)


def test_clip_mask_exactly_the_window_length_keeps_two_reveal_frames() -> None:
    # 30 fps * 1.0 s = 30 clip frames against a 30-frame span: the clamp keeps
    # reveal_end at full_start + 1 so the tail survives.
    assert compute_reveal_frame_range(0, 30, 1.0, 30.0) == (0, 1, True)


def test_clip_mask_longer_than_the_window_is_clamped_not_collapsed() -> None:
    assert compute_reveal_frame_range(100, 130, 5.0, 30.0) == (100, 101, True)


def test_two_frame_window_keeps_its_second_frame() -> None:
    # total_span == 1 clamps the clip to zero frames: the window stays whole.
    assert compute_reveal_frame_range(0, 1, 1.0, 30.0) == (0, 1, True)


def test_single_frame_window_collapses_without_a_negative_clip() -> None:
    assert compute_reveal_frame_range(5, 5, 1.0, 30.0) == (5, 5, False)


def test_clamp_is_logged_once_per_process(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import modules.shared.src.animator.utility_animator_clip_warning as clip_mod

    with caplog.at_level(logging.WARNING, logger=clip_mod.__name__):
        warn_clip_clamped(0, 30, 1.0, 30.0)
        warn_clip_clamped(0, 30, 1.0, 30.0)

    warnings = [r for r in caplog.records if "clamping the hold" in r.getMessage()]
    assert len(warnings) == 1


def test_clamp_is_silent_when_no_clip_is_clamped(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import modules.shared.src.animator.utility_animator_clip_warning as clip_mod

    with caplog.at_level(logging.WARNING, logger=clip_mod.__name__):
        result = compute_reveal_frame_range(0, 100, 0.5, 30.0)
    assert result == (0, 85, False)
    assert caplog.records == []
