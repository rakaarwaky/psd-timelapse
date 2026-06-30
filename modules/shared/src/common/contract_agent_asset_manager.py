# PURPOSE: Protocol for asset management operations

from typing import Protocol, runtime_checkable, Any, List, Dict
from abc import abstractmethod
from dataclasses import dataclass, field

from .taxonomy_common_vo import ResultBox, PsdValidationResult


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
