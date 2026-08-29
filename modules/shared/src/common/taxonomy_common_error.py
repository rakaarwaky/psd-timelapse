"""Cross-cutting common domain error types."""

from __future__ import annotations


class CommonDomainError(Exception):
    """Base exception for cross-cutting domain errors."""


class PipelineCancelledError(RuntimeError):
    """Raised when a running sequential render pipeline is cancelled."""


class ConfigurationError(CommonDomainError, ValueError):
    """Raised when application or pipeline configuration is invalid."""


class DomainValidationError(CommonDomainError, ValueError):
    """Raised when domain value object or entity validation fails."""


class ResourceNotFoundError(CommonDomainError, FileNotFoundError):
    """Raised when a required file, directory, or asset cannot be found."""


class ResourceConflictError(CommonDomainError, RuntimeError):
    """Raised when a concurrent or conflicting job/pipeline is already active."""


class PipelineTimeoutError(CommonDomainError, TimeoutError):
    """Raised when a pipeline stage or process exceeds its allotted timeout."""


__all__ = [
    "CommonDomainError",
    "ConfigurationError",
    "DomainValidationError",
    "PipelineCancelledError",
    "PipelineTimeoutError",
    "ResourceConflictError",
    "ResourceNotFoundError",
]
