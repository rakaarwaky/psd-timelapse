# PURPOSE: Animation-related error types

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    FrameIndex,
    JobId,
    LayerNameValue,
    ReasonValue,
)
from ..common.taxonomy_common_vo import Uuid, LayerId
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Animation Error Category ──


class AnimationErrorCategory(StrEnum):
    """Animation error category constants."""

    TIMELINE_EMPTY = "animation.timeline_empty"
    INVALID_KEYFRAME = "animation.invalid_keyframe"
    BEZIER_PATH_FAILED = "animation.bezier_path_failed"
    LAYER_NOT_FOUND = "animation.layer_not_found"
    BRUSH_REVEAL_FAILED = "animation.brush_reveal_failed"
    DRAG_ANIMATION_FAILED = "animation.drag_animation_failed"
    EASING_FAILED = "animation.easing_failed"


# ── Timeline Empty Error ──


@dataclass(frozen=True)
class TimelineEmptyError(FatalError):
    """Animation timeline has no actions to execute."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "TimelineEmptyError":
        return TimelineEmptyError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.TIMELINE_EMPTY),
            message=ErrorMessage(f"Animation timeline is empty for job {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Invalid Keyframe Error ──


@dataclass(frozen=True)
class InvalidKeyframeError(RecoverableError):
    """Keyframe data is invalid or inconsistent."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    frame_index: FrameIndex = field(default_factory=lambda: FrameIndex(0))

    @staticmethod
    def create(
        job_id: JobId, frame_index: FrameIndex, reason: ReasonValue
    ) -> "InvalidKeyframeError":
        return InvalidKeyframeError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.INVALID_KEYFRAME),
            message=ErrorMessage(
                f"Invalid keyframe at frame {frame_index.value} for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "frame_index": frame_index.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            frame_index=frame_index,
        )


# ── Layer Not Found Error ──


@dataclass(frozen=True)
class AnimationLayerNotFoundError(RecoverableError):
    """Animation references a layer that does not exist."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    layer_id: Optional[LayerId] = None
    layer_name: LayerNameValue = field(default_factory=lambda: LayerNameValue(""))

    @staticmethod
    def create(
        job_id: JobId, layer_id: LayerId, layer_name: LayerNameValue
    ) -> "AnimationLayerNotFoundError":
        return AnimationLayerNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.LAYER_NOT_FOUND),
            message=ErrorMessage(
                f"Layer '{layer_name.value}' not found for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "layer_id": str(layer_id.value),
                    "layer_name": layer_name.value,
                }
            ),
            job_id=job_id,
            layer_id=layer_id,
            layer_name=layer_name,
        )


# ── Bezier Path Failed Error ──


@dataclass(frozen=True)
class BezierPathFailedError(RecoverableError):
    """Failed to compute bezier interpolation for animation path."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId, reason: ReasonValue) -> "BezierPathFailedError":
        return BezierPathFailedError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.BEZIER_PATH_FAILED),
            message=ErrorMessage(
                f"Failed to compute bezier path for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
        )


# ── Brush Reveal Failed Error ──


@dataclass(frozen=True)
class BrushRevealFailedError(RecoverableError):
    """Failed to apply brush stroke reveal animation."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    layer_id: Optional[LayerId] = None

    @staticmethod
    def create(
        job_id: JobId, layer_id: LayerId, reason: ReasonValue
    ) -> "BrushRevealFailedError":
        return BrushRevealFailedError(
            error_id=Uuid(),
            category=ErrorCategory(AnimationErrorCategory.BRUSH_REVEAL_FAILED),
            message=ErrorMessage(
                f"Brush reveal failed for layer {str(layer_id.value)} in job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "layer_id": str(layer_id.value),
                    "reason": reason.value,
                }
            ),
            job_id=job_id,
            layer_id=layer_id,
        )


__all__ = [
    "AnimationErrorCategory",
    "TimelineEmptyError",
    "InvalidKeyframeError",
    "AnimationLayerNotFoundError",
    "BezierPathFailedError",
    "BrushRevealFailedError",
]
