# PURPOSE: Protocol for asset management operations

from abc import ABC, abstractmethod


from ..common.taxonomy_common_vo import FilePath
from .taxonomy_scripting_asset_vo import (
    AssetValidationResult,
    AssetMetadata,
    AssetContext,
)


_ASSET_EXPORTS = (AssetValidationResult, AssetMetadata, AssetContext)


class AssetManager(ABC):
    """
    Role: The Librarian
    Responsibility: Manages the lifecycle of media assets, including
    validation, context loading, and integrity checking.
    """

    @abstractmethod
    def validate_asset(self, asset_path: FilePath) -> AssetValidationResult:
        """Validate asset integrity and structure."""
        ...

    @abstractmethod
    def load_asset_context(self, asset_path: FilePath) -> AssetContext:
        """Load asset into a rich operational context."""
        ...


__all__ = [
    "AssetManager",
    *(export.__name__ for export in _ASSET_EXPORTS),
]
