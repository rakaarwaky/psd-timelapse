"""Goal: BaseEntity protocol — all domain entities must implement identity and serialization."""

from __future__ import annotations

from typing import Any, Dict, Protocol, Type, TypeVar, runtime_checkable

T = TypeVar("T", bound="BaseEntity")


@runtime_checkable
class BaseEntity(Protocol):
    """Protocol for all Domain Entities. Every entity must have identity and serialization."""

    @property
    def id(self) -> Any:
        """Entities must have a unique identifier."""
        ...

    def to_dict(self) -> Dict[str, Any]:
        """Serialize entity state to dictionary."""
        ...

    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """Reconstruct entity from dictionary."""
        ...


__all__ = ["BaseEntity"]
