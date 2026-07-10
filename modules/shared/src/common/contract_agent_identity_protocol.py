# PURPOSE: Port for identity management operations

from abc import ABC, abstractmethod
from uuid import UUID

from .taxonomy_common_vo import PersistentIdentity, IdentityStatus


class IdentityManager(ABC):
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
    def update_identity(self, uuid: UUID, name: str | None = None, category: str | None = None) -> PersistentIdentity:
        """Update an existing identity record."""
        ...

    @abstractmethod
    def get_identity(self, uuid: UUID) -> PersistentIdentity | None:
        """Retrieve identity record by UUID."""
        ...

    @abstractmethod
    def set_status(self, uuid: UUID, status: IdentityStatus) -> PersistentIdentity:
        """Update the lifecycle status of an identity."""
        ...
