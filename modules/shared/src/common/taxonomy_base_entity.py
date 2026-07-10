# PURPOSE: Base entity classes for domain objects

from typing import Protocol, TypeVar, runtime_checkable

from .taxonomy_event_constant import LIFECYCLEEVENTNAME_JOB_SUBMITTED

T = TypeVar("T", bound="BaseEntity")


@runtime_checkable
class BaseEntity(Protocol):
    """Protocol for all Domain Entities. Every entity must have identity and serialization."""

    _default_event: str = LIFECYCLEEVENTNAME_JOB_SUBMITTED

    @property
    def id(self) -> object:
        """Entities must have a unique identifier."""
        ...

    def to_dict(self):
        """Serialize entity state to dictionary."""
        ...

    @classmethod
    def from_dict(cls, data) -> "BaseEntity":
        """Reconstruct entity from dictionary."""
        ...


__all__ = ["BaseEntity", "LIFECYCLEEVENTNAME_JOB_SUBMITTED"]
