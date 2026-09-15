"""Timeline frame-range calculations shared across Animator capabilities."""

import logging

_LOGGER = logging.getLogger(__name__)
_CLIP_CLAMP_WARNED = False


def compute_reveal_frame_range(
    full_start: int,
    full_end: int,
    clip_duration: float,
    fps: float,
) -> tuple[int, int]:
    """Compute the active animation (reveal) frame range.

    The reveal ends at ``full_end - clip_duration * fps``, clamped so it
    never precedes ``full_start``. The clip-mask hold occupies the tail of
    the full range.

    A clip mask at least as long as the reveal window would collapse that
    window to its first frame and delete the intended tail, so the clip is
    clamped to ``total_span - 1`` frames instead and reported once.

    Returns:
        ``(reveal_start, reveal_end)`` inclusive frame numbers.
    """
    clip_frame_count = round(clip_duration * fps)
    total_span = full_end - full_start
    if total_span >= 1 and clip_frame_count >= total_span:
        clip_frame_count = total_span - 1
        _warn_clip_clamped(full_start, full_end, clip_duration, fps)
    reveal_end = max(full_start, full_end - clip_frame_count)
    return full_start, reveal_end


def _warn_clip_clamped(
    full_start: int, full_end: int, clip_duration: float, fps: float
) -> None:
    """Report the first collapsed clip mask; repeats would only add noise."""
    global _CLIP_CLAMP_WARNED  # process-wide log-once latch

    if _CLIP_CLAMP_WARNED:
        return
    _CLIP_CLAMP_WARNED = True
    _LOGGER.warning(
        "Clip mask %.3fs at %.1f fps is at least as long as the reveal window "
        "frames %d-%d; clamping the hold so the reveal keeps its tail.",
        clip_duration,
        fps,
        full_start,
        full_end,
    )


__all__ = ["compute_reveal_frame_range"]
