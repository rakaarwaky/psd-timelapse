"""Goal: Base domain error — all errors inherit from this for uniform catching."""

from __future__ import annotations

from dataclasses import dataclass, field

# Cross-domain imports
from src.domain.Base.Base_event_types import (
    ErrorCategory,
    ErrorMessage,
    ErrorContext,
)
from src.taxonomy._01_value_objects.Core_Primitives import Uuid


# ── Base Domain Error ──


@dataclass(frozen=True)
class BaseDomainError(Exception):
    """Base for all domain errors. Caught uniformly by error handlers."""

    error_id: Uuid
    category: ErrorCategory
    message: ErrorMessage
    context: ErrorContext = field(default_factory=ErrorContext)

    def __str__(self) -> str:
        ctx = f" | context: {self.context.data}" if self.context.data else ""
        return f"[{self.category.value}] {self.message.value}{ctx}"


# ── Recoverable Error ──


@dataclass(frozen=True)
class RecoverableError(BaseDomainError):
    """Error that can be retried or recovered from."""

    retry_count: int = 0
    max_retries: int = 3

    @property
    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries


# ── Fatal Error ──


@dataclass(frozen=True)
class FatalError(BaseDomainError):
    """Error that cannot be recovered from. Pipeline must abort."""

    pass


# ── Warning ──


@dataclass(frozen=True)
class SystemWarning:
    """Non-fatal warning that does not stop processing."""

    category: ErrorCategory
    message: ErrorMessage
    context: ErrorContext = field(default_factory=ErrorContext)

    def __str__(self) -> str:
        ctx = f" | context: {self.context.data}" if self.context.data else ""
        return f"[WARNING:{self.category.value}] {self.message.value}{ctx}"


__all__ = [
    "BaseDomainError",
    "RecoverableError",
    "FatalError",
    "SystemWarning",
]
