"""Domain error types for the PSD Timelapse Scripting module."""

from __future__ import annotations


class ScriptingError(Exception):
    """Base exception for all Scripting domain errors."""


class PsdParseError(ScriptingError, ValueError):
    """Raised when parsing or reading a PSD binary/document fails."""


class PsdValidationError(ScriptingError, ValueError):
    """Raised when PSD dimensions, layer count, or structure fail validation."""


class LayerClassificationError(ScriptingError, ValueError):
    """Raised when classifying a layer category or reveal style fails."""


class TimelineCalculationError(ScriptingError, ValueError):
    """Raised when timeline interval or frame budgeting calculation fails."""


class ScriptingManifestError(ScriptingError, ValueError):
    """Raised when writing or validating a Scripting manifest fails."""


__all__ = [
    "LayerClassificationError",
    "PsdParseError",
    "PsdValidationError",
    "ScriptingError",
    "ScriptingManifestError",
    "TimelineCalculationError",
]
