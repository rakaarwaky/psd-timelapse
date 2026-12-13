"""Log-once reporting for reveal windows whose clip mask is clamped.

The latch is a :class:`logging.Filter` rather than a module-level global:
it is idempotent, testable in isolation, and attachable to the logger
instead of leaking mutable state through the module namespace.
"""

import logging


class _ClipClampWarnedFilter(logging.Filter):
    """Suppress repeat warnings; the first report carries the cause."""

    def __init__(self) -> None:
        super().__init__()
        self._warned = False

    def filter(self, record: logging.LogRecord) -> bool:
        if self._warned:
            return False
        self._warned = True
        return True

    def reset(self) -> None:
        """Clear the latch (test helper)."""
        self._warned = False


_logger = logging.getLogger(__name__)
_clip_clamp_filter = _ClipClampWarnedFilter()
_logger.addFilter(_clip_clamp_filter)


def warn_clip_clamped(
    full_start: int, full_end: int, clip_duration: float, fps: float
) -> None:
    """Report the first collapsed clip mask; repeats are suppressed."""
    _logger.warning(
        "Clip mask %.3fs at %.1f fps is at least as long as the reveal window "
        "frames %d-%d; clamping the hold so the reveal keeps its tail.",
        clip_duration,
        fps,
        full_start,
        full_end,
    )


__all__ = ["warn_clip_clamped"]
