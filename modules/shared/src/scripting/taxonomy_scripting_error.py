"""
Purpose: Shared scripting domain error types for PSD parsing and validation failures.
"""

from typing import Dict

from modules.shared.src.common.taxonomy_base_event import ErrorMessage
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
)


class ScriptingError(Exception):
    """Base scripting error."""

    def __init__(self, message: ErrorMessage, context: Dict[str, object] | None = None) -> None:
        super().__init__(message.value)
        self.context = context or {}

    def __str__(self) -> str:
        if self.context:
            return f"{super().__str__()} | context: {self.context}"
        return super().__str__()


class PsdNotFoundError(ScriptingError):
    """Raised when a PSD file cannot be found at the specified path."""

    def __init__(self, file_path: PsdFilePathVO) -> None:
        super().__init__(
            f"PSD file not found: {file_path.value}",
            context={"file_path": file_path.value},
        )
        self.file_path = file_path


class PsdParseError(ScriptingError):
    """Raised when a PSD file cannot be parsed."""

    def __init__(
        self,
        file_path: PsdFilePathVO,
        reason: ReasonVO = ReasonVO("Unknown parse error"),
    ) -> None:
        super().__init__(
            f"Failed to parse PSD: {reason.value}",
            context={"file_path": file_path.value, "reason": reason.value},
        )
        self.file_path = file_path
        self.reason = reason


class LayerClassificationError(ScriptingError):
    """Raised when layer classification fails."""

    def __init__(
        self,
        layer_name: LayerNameVO,
        reason: ReasonVO = ReasonVO("Classification failed"),
    ) -> None:
        super().__init__(
            f"Failed to classify layer '{layer_name.value}': {reason.value}",
            context={"layer_name": layer_name.value, "reason": reason.value},
        )
        self.layer_name = layer_name
        self.reason = reason


class TimelinePlanningError(ScriptingError):
    """Raised when timeline planning fails."""

    def __init__(self, reason: ReasonVO = ReasonVO("Timeline planning failed")) -> None:
        super().__init__(
            f"Timeline planning error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


class ValidationError(ScriptingError):
    """Raised when PSD validation fails."""

    def __init__(self, reason: ReasonVO = ReasonVO("Validation failed")) -> None:
        super().__init__(
            f"Validation error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


class ProjectKeyError(ScriptingError):
    """Raised when a project key is invalid (recoverable)."""

    def __init__(self, project_key: ProjectKeyVO) -> None:
        super().__init__(
            f"Invalid project key: {project_key.value}",
            context={"project_key": project_key.value},
        )
        self.project_key = project_key


class ManifestGenerationError(ScriptingError):
    """Raised when manifest generation fails."""

    def __init__(
        self, reason: ReasonVO = ReasonVO("Manifest generation failed")
    ) -> None:
        super().__init__(
            f"Manifest generation error: {reason.value}",
            context={"reason": reason.value},
        )
        self.reason = reason


__all__ = [
    "ScriptingError",
    "PsdNotFoundError",
    "PsdParseError",
    "LayerClassificationError",
    "TimelinePlanningError",
    "ValidationError",
    "ProjectKeyError",
    "ManifestGenerationError",
]
