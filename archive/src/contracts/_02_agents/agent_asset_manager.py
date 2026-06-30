"""
Module: agent_asset_manager.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_asset_manager` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_asset_manager` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `AssetValidationResult, AssetMetadata, AssetContext` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_asset_manager.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable, Any, List, Dict
from abc import abstractmethod
from dataclasses import dataclass, field

from src.core._01_taxonomy._01_value_objects._00_primitives.result_value import (
    ResultBox,
)
from src.core._01_taxonomy._01_value_objects._05_psd.psd_validation_result import (
    ValidationIssue,
)


@dataclass(frozen=True)
class AssetValidationResult:
    """Result of an asset validation operation."""

    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)


@dataclass(frozen=True)
class AssetMetadata:
    """Metadata for a media asset."""

    asset_id: str
    asset_type: str
    file_path: str
    size_bytes: int
    created_at: Any
    modified_at: Any
    checksum: str = ""


@dataclass(frozen=True)
class AssetContext:
    """Operational context for an asset."""

    metadata: AssetMetadata
    structure: Dict[str, Any]
    dependencies: List[str] = field(default_factory=list)


@runtime_checkable
class AssetManager(Protocol):
    """
    Role: The Librarian
    Responsibility: Manages the lifecycle of media assets, including
    validation, context loading, and integrity checking.
    """

    @abstractmethod
    def validate_asset(self, asset_path: str) -> AssetValidationResult:
        """Validate asset integrity and structure."""
        ...

    @abstractmethod
    def load_asset_context(self, asset_path: str) -> AssetContext:
        """Load asset into a rich operational context."""
        ...
