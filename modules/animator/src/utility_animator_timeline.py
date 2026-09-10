"""Timeline frame-range calculations shared across Animator capabilities."""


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

    Returns:
        ``(reveal_start, reveal_end)`` inclusive frame numbers.
    """
    clip_frame_count = round(clip_duration * fps)
    reveal_end = max(full_start, full_end - clip_frame_count)
    return full_start, reveal_end


__all__ = ["compute_reveal_frame_range"]
