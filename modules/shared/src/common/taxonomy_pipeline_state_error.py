"""Domain errors for pipeline state transitions."""

from __future__ import annotations

from modules.shared.src.common.taxonomy_common_error import CommonDomainError
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage


class PipelineStateError(CommonDomainError, RuntimeError):
    """Raised when pipeline state transitions or validations fail."""

    def __init__(
        self, message: object = "", stage: PipelineStage | None = None
    ) -> None:
        super().__init__(str(message))
        self.stage = stage


class PipelineCancelledError(CommonDomainError, RuntimeError):
    """Raised when a running sequential render pipeline is cancelled."""


__all__ = [
    "PipelineCancelledError",
    "PipelineStateError",
]
