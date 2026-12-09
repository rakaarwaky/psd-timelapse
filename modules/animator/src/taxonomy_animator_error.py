"""Domain error types for the PSD Timelapse Animator module."""

from __future__ import annotations


class AnimatorError(Exception):
    """Base exception for all Animator domain errors."""


class TrajectoryGenerationError(AnimatorError, ValueError):
    """Raised when calculating or interpolating a motion trajectory fails."""


class BrushPathError(AnimatorError, ValueError):
    """Raised when generating brush stroke paths or keyframes fails."""


class DragPathError(AnimatorError, ValueError):
    """Raised when generating drag/slide motion paths fails."""


class KeyframeInterpolationError(AnimatorError, ValueError):
    """Raised when interpolating keyframes across timeline frames fails."""


class AnimatorManifestError(AnimatorError, ValueError):
    """Raised when serializing or validating an Animator manifest fails."""


__all__ = [
    "AnimatorError",
    "AnimatorManifestError",
    "BrushPathError",
    "DragPathError",
    "KeyframeInterpolationError",
    "TrajectoryGenerationError",
]
