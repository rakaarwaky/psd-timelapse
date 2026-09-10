from __future__ import annotations

from enum import StrEnum
from typing import TYPE_CHECKING

from modules.shared.src.common.taxonomy_common_error import (
    CommonDomainError,
    ConfigurationError,
    ResourceConflictError,
    ResourceNotFoundError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage

if TYPE_CHECKING:
    from modules.shared.src.system.taxonomy_system_vo import MessageVO


class SystemError(CommonDomainError):
    """Base exception for all System domain errors."""


class JobNotFoundError(SystemError, ResourceNotFoundError, KeyError):
    """Raised when looking up a non-existent or unknown run_id."""


class JobConflictError(SystemError, ResourceConflictError, RuntimeError):
    """Raised when attempting to execute while another job is active."""


class WorkspacePreparationError(SystemError, ResourceNotFoundError, OSError):
    """Raised when preparing run workspace or directories fails."""


class SystemConfigError(SystemError, ConfigurationError, ValueError):
    """Raised when system settings or overrides are invalid."""


class SystemErrorCode(StrEnum):
    """Machine-readable P0 controller error identifiers."""

    CONFIG_INVALID = "CONFIG_INVALID"
    INPUT_MISSING = "INPUT_MISSING"
    INPUT_UNSUPPORTED = "INPUT_UNSUPPORTED"
    ACTIVE_JOB_CONFLICT = "ACTIVE_JOB_CONFLICT"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    PLANNING_FAILED = "PLANNING_FAILED"
    ANIMATION_FAILED = "ANIMATION_FAILED"
    COMPOSITING_FAILED = "COMPOSITING_FAILED"
    ENCODING_FAILED = "ENCODING_FAILED"
    CANCELED_BY_CALLER = "CANCELED_BY_CALLER"
    CLEANUP_FAILED = "CLEANUP_FAILED"
    OUTPUT_UNAVAILABLE = "OUTPUT_UNAVAILABLE"


class SystemControllerError(RuntimeError):
    """Structured controller failure carrying stage and machine-readable code."""

    def __init__(
        self,
        code: SystemErrorCode,
        message: MessageVO,
        stage: PipelineStage,
    ) -> None:
        self.code = code
        self.message = message
        self.stage = stage
        super().__init__(message.value)


__all__ = [
    "JobConflictError",
    "JobNotFoundError",
    "SystemConfigError",
    "SystemControllerError",
    "SystemError",
    "SystemErrorCode",
    "WorkspacePreparationError",
]
