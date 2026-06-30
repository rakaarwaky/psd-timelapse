"""
Module: agent_identity_manager.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_identity_manager` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_identity_manager` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `IdentityManager` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_identity_manager.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable, Any, Optional, Dict
from abc import abstractmethod
from uuid import UUID

from src.core._01_taxonomy._02_entities._01_identity.persistent_identity import (
    PersistentIdentity,
    IdentityMetadata,
)
from src.core._01_taxonomy._01_value_objects._00_primitives.identity_status import (
    IdentityStatus,
    IdentityRelationshipType,
)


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
