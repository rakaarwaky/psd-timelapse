# PURPOSE: Protocol for identity management operations

from typing import Protocol, runtime_checkable, Any, Optional, Dict
from abc import abstractmethod
from uuid import UUID

from .taxonomy_common_types import PersistentIdentity, IdentityStatus

@runtime_checkable
class IdentityManager(Protocol):
    """
    Role: The Registrar
    Responsibility: Manages the unique, persistent identity of domain objects,
    ensuring traceability and consistent referencing across the system.
    """

    @abstractmethod
    def register_identity(self, name: str, category: str) -> PersistentIdentity:
        """Create and register a new identity."""
        ...

    @abstractmethod
    def update_identity(self, uuid: UUID, **kwargs) -> PersistentIdentity:
        """Update an existing identity record."""
        ...

    @abstractmethod
    def get_identity(self, uuid: UUID) -> Optional[PersistentIdentity]:
        """Retrieve identity record by UUID."""
        ...

    @abstractmethod
    def set_status(self, uuid: UUID, status: IdentityStatus) -> PersistentIdentity:
        """Update the lifecycle status of an identity."""
        ...
