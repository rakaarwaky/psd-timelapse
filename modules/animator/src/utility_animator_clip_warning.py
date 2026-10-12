"""Log-once reporting for reveal windows whose clip mask is clamped."""

import logging

_LOGGER = logging.getLogger(__name__)

_CLIP_CLAMP_WARNED = False  # process-wide log-once latch


def warn_clip_clamped(
    full_start: int, full_end: int, clip_duration: float, fps: float
) -> None:
    """Report the first collapsed clip mask; repeats would only add noise.

    The latch is process-wide on purpose: the same clamped mask recurs on
    every layer of a re-run, and the first report already carries the cause.
    """
    global _CLIP_CLAMP_WARNED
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


__all__ = ["warn_clip_clamped"]
