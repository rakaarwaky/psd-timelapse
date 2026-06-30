"""
Module: agent_system_governor.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_system_governor` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_system_governor` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `SystemGovernor` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_system_governor.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable
from abc import abstractmethod
from pathlib import Path

from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    ResultBox,
)


@runtime_checkable
class SystemGovernor(Protocol):
    """
    Role: The Resource Manager
    Responsibility: Handles file I/O, memory management, resource
    allocation, and cross-system coordination (document loading, saving).
    """

    @abstractmethod
    def load_document(self, path: Path) -> ResultBox:
        """Load a document from the filesystem."""
        ...

    @abstractmethod
    def save_document(self, path: Path) -> ResultBox:
        """Persist the current document to the filesystem."""
        ...

    @abstractmethod
    def allocate_resource(self, resource_type: str, amount: int) -> ResultBox:
        """Request allocation of a system resource."""
        ...

    @abstractmethod
    def release_resource(self, resource_id: str) -> ResultBox:
        """Release a previously allocated resource."""
        ...

    @abstractmethod
    def get_system_health(self) -> dict:
        """Return current system health metrics (memory, CPU, etc.)."""
        ...
