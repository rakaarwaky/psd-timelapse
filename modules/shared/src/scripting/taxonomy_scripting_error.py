"""
Shared scripting domain errors.
"""

from __future__ import annotations

from dataclasses import dataclass

from modules.shared.src.common.taxonomy_base_error import FatalError, RecoverableError
from modules.shared.src.common.taxonomy_base_event import (
    ErrorCategory,
    ErrorMessage,
    ErrorContext,
)
from modules.shared.src.common.taxonomy_common_types import Uuid
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    LayerNameVO,
    ProjectKeyVO,
    ReasonVO,
)


@dataclass(frozen=True)
class ScriptingError(FatalError):
    """Base scripting error."""

    pass


@dataclass(frozen=True)
class PsdNotFoundError(ScriptingError):
    """Raised when a PSD file cannot be found at the specified path."""

    file_path: PsdFilePathVO

    @staticmethod
    def create(file_path: PsdFilePathVO) -> "PsdNotFoundError":
        return PsdNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.psd_not_found"),
            message=ErrorMessage(f"PSD file not found: {file_path.value}"),
            context=ErrorContext(data={"file_path": file_path.value}),
            file_path=file_path,
        )


@dataclass(frozen=True)
class PsdParseError(ScriptingError):
    """Raised when a PSD file cannot be parsed."""

    file_path: PsdFilePathVO
    reason: ReasonVO

    @staticmethod
    def create(
        file_path: PsdFilePathVO, reason: ReasonVO = ReasonVO("Unknown parse error")
    ) -> "PsdParseError":
        return PsdParseError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.psd_parse_error"),
            message=ErrorMessage(f"Failed to parse PSD: {reason.value}"),
            context=ErrorContext(
                data={"file_path": file_path.value, "reason": reason.value}
            ),
            file_path=file_path,
            reason=reason,
        )


@dataclass(frozen=True)
class LayerClassificationError(ScriptingError):
    """Raised when layer classification fails."""

    layer_name: LayerNameVO
    reason: ReasonVO

    @staticmethod
    def create(
        layer_name: LayerNameVO, reason: ReasonVO = ReasonVO("Classification failed")
    ) -> "LayerClassificationError":
        return LayerClassificationError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.layer_classification_error"),
            message=ErrorMessage(
                f"Failed to classify layer '{layer_name.value}': {reason.value}"
            ),
            context=ErrorContext(
                data={"layer_name": layer_name.value, "reason": reason.value}
            ),
            layer_name=layer_name,
            reason=reason,
        )


@dataclass(frozen=True)
class TimelinePlanningError(ScriptingError):
    """Raised when timeline planning fails."""

    reason: ReasonVO

    @staticmethod
    def create(
        reason: ReasonVO = ReasonVO("Timeline planning failed"),
    ) -> "TimelinePlanningError":
        return TimelinePlanningError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.timeline_planning_error"),
            message=ErrorMessage(f"Timeline planning error: {reason.value}"),
            context=ErrorContext(data={"reason": reason.value}),
            reason=reason,
        )


@dataclass(frozen=True)
class ValidationError(ScriptingError):
    """Raised when PSD validation fails."""

    reason: ReasonVO

    @staticmethod
    def create(reason: ReasonVO = ReasonVO("Validation failed")) -> "ValidationError":
        return ValidationError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.validation_error"),
            message=ErrorMessage(f"Validation error: {reason.value}"),
            context=ErrorContext(data={"reason": reason.value}),
            reason=reason,
        )


@dataclass(frozen=True)
class ProjectKeyError(RecoverableError):
    """Raised when a project key is invalid (recoverable)."""

    project_key: ProjectKeyVO

    @staticmethod
    def create(project_key: ProjectKeyVO) -> "ProjectKeyError":
        return ProjectKeyError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.invalid_project_key"),
            message=ErrorMessage(f"Invalid project key: {project_key.value}"),
            context=ErrorContext(data={"project_key": project_key.value}),
            project_key=project_key,
        )


@dataclass(frozen=True)
class ManifestGenerationError(ScriptingError):
    """Raised when manifest generation fails."""

    reason: ReasonVO

    @staticmethod
    def create(
        reason: ReasonVO = ReasonVO("Manifest generation failed"),
    ) -> "ManifestGenerationError":
        return ManifestGenerationError(
            error_id=Uuid(),
            category=ErrorCategory("scripting.manifest_generation_error"),
            message=ErrorMessage(f"Manifest generation error: {reason.value}"),
            context=ErrorContext(data={"reason": reason.value}),
            reason=reason,
        )
