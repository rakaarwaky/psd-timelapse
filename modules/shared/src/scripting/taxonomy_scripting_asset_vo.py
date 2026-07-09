# PURPOSE: Asset management value objects

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from ..common.taxonomy_common_vo import ValidationIssue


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


__all__ = [
    "AssetValidationResult",
    "AssetMetadata",
    "AssetContext",
]
