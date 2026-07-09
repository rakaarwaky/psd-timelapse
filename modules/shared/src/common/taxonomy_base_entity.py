# PURPOSE: Base entity classes for domain objects

from typing import Protocol, TypeVar, runtime_checkable

T = TypeVar("T", bound="BaseEntity")


@runtime_checkable
class BaseEntity(Protocol):
    """Protocol for all Domain Entities. Every entity must have identity and serialization."""

    @property
    def id(self) -> object:
        """Entities must have a unique identifier."""
        ...

    def to_dict(self) -> dict[str, object]:
        """Serialize entity state to dictionary."""
        ...

    @classmethod
    def from_dict(cls: type["BaseEntity"], data: dict[str, object]) -> "BaseEntity":
        """Reconstruct entity from dictionary."""
        ...


__all__ = ["BaseEntity"]
