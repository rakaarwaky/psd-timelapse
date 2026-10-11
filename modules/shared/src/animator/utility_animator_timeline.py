"""Timeline frame-range calculations shared across Animator capabilities."""


def compute_reveal_frame_range(
    full_start: int,
    full_end: int,
    clip_duration: float,
    fps: float,
) -> tuple[int, int, bool]:
    """Compute the active animation (reveal) frame range.

    The reveal ends at ``full_end - clip_duration * fps``, clamped so it
    never precedes ``full_start``. The clip-mask hold occupies the tail of
    the full range.

    A clip mask at least as long as the reveal window would collapse that
    window to its first frame and delete the intended tail, so the clip is
    clamped to ``total_span - 1`` frames instead.

    Returns:
        ``(reveal_start, reveal_end, clamped)`` inclusive frame numbers and
        whether the clip mask was clamped. The log-once decision stays with
        the caller (the orchestrator), keeping this utility stateless.
    """
    clip_frame_count = round(clip_duration * fps)
    total_span = full_end - full_start
    clamped = False
    if total_span >= 1 and clip_frame_count >= total_span:
        clip_frame_count = total_span - 1
        clamped = True
    reveal_end = max(full_start, full_end - clip_frame_count)
    return full_start, reveal_end, clamped


__all__ = ["compute_reveal_frame_range"]
