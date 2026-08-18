"""Domain errors for the sequential PSD-to-MP4 pipeline."""


class PipelineCancelledError(RuntimeError):
    """Raised when a running sequential render is cancelled."""
