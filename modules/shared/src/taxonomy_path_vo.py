"""Cross-feature path value objects shared by scripting, compositor, and animator."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PsdFilePathVO:
    """Absolute path to a PSD file."""

    value: str


@dataclass(frozen=True)
class ManifestPathVO:
    """Filesystem path where a render manifest is written."""

    value: str


__all__ = ["ManifestPathVO", "PsdFilePathVO"]
