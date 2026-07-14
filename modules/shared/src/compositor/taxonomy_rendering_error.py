# PURPOSE: Rendering error types

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Optional

# Cross-domain imports
from ..common.taxonomy_base_event import (
    Codec,
    ErrorCategory,
    ErrorContext,
    ErrorMessage,
    FFmpegStderr,
    JobId,
    OutputPath,
    ResourceType,
)
from ..common.taxonomy_common_vo import Uuid
from ..common.taxonomy_base_error import RecoverableError, FatalError


# ── Render Error Category ──


class RenderErrorCategory(StrEnum):
    """Rendering error category constants."""

    ENCODING_FAILED = "render.encoding_failed"
    FFMPEG_NOT_FOUND = "render.ffmpeg_not_found"
    INVALID_CODEC = "render.invalid_codec"
    OUTPUT_WRITE_FAILED = "render.output_write_failed"
    FRAME_BUFFER_OVERFLOW = "render.frame_buffer_overflow"
    RESOURCE_EXHAUSTED = "render.resource_exhausted"


# ── Encoding Failed Error ──


@dataclass(frozen=True)
class EncodingFailedError(RecoverableError):
    """FFmpeg encoding failed during rendering."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    ffmpeg_stderr: Optional[FFmpegStderr] = None

    @staticmethod
    def create(
        job_id: JobId, ffmpeg_stderr: Optional[str] = None
    ) -> "EncodingFailedError":
        return EncodingFailedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.ENCODING_FAILED),
            message=ErrorMessage(f"Video encoding failed for job {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "ffmpeg_stderr": ffmpeg_stderr,
                }
            ),
            job_id=job_id,
            ffmpeg_stderr=FFmpegStderr(ffmpeg_stderr) if ffmpeg_stderr else None,
        )


# ── FFmpeg Not Found Error ──


@dataclass(frozen=True)
class FFmpegNotFoundError(FatalError):
    """FFmpeg binary not found in system PATH."""

    @staticmethod
    def create() -> "FFmpegNotFoundError":
        return FFmpegNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.FFMPEG_NOT_FOUND),
            message=ErrorMessage(
                "FFmpeg binary not found. Please install FFmpeg and ensure it's in PATH."
            ),
            context=ErrorContext(
                data={"hint": "apt install ffmpeg or download from https://ffmpeg.org"}
            ),
        )


# ── Invalid Codec Error ──


@dataclass(frozen=True)
class InvalidCodecError(FatalError):
    """Specified codec is not supported by FFmpeg."""

    requested_codec: Codec = field(default_factory=lambda: Codec(""))

    @staticmethod
    def create(requested_codec: Codec) -> "InvalidCodecError":
        return InvalidCodecError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.INVALID_CODEC),
            message=ErrorMessage(f"Unsupported codec: {requested_codec.value}"),
            context=ErrorContext(
                data={
                    "requested_codec": requested_codec.value,
                    "supported": ["libx264", "libx265", "libvpx-vp9"],
                }
            ),
            requested_codec=requested_codec,
        )


# ── Output Write Failed Error ──


@dataclass(frozen=True)
class OutputWriteFailedError(FatalError):
    """Failed to write output video file."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    output_path: OutputPath = field(default_factory=lambda: OutputPath(""))

    @staticmethod
    def create(
        job_id: JobId, output_path: OutputPath, original_error: str
    ) -> "OutputWriteFailedError":
        return OutputWriteFailedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.OUTPUT_WRITE_FAILED),
            message=ErrorMessage(f"Failed to write output to {output_path.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "output_path": output_path.value,
                    "original_error": original_error,
                }
            ),
            job_id=job_id,
            output_path=output_path,
        )


# ── Resource Exhausted Error ──


@dataclass(frozen=True)
class ResourceExhaustedError(RecoverableError):
    """System resources (memory/disk) exhausted during rendering."""

    resource_type: ResourceType = field(default_factory=lambda: ResourceType(""))
    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(
        job_id: JobId, resource_type: ResourceType, available: float, required: float
    ) -> "ResourceExhaustedError":
        return ResourceExhaustedError(
            error_id=Uuid(),
            category=ErrorCategory(RenderErrorCategory.RESOURCE_EXHAUSTED),
            message=ErrorMessage(
                f"{resource_type.value} exhausted: available={available:.0f}, required={required:.0f}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "resource_type": resource_type.value,
                    "available": available,
                    "required": required,
                }
            ),
            job_id=job_id,
            resource_type=resource_type,
        )


__all__ = [
    "RenderErrorCategory",
    "EncodingFailedError",
    "FFmpegNotFoundError",
    "InvalidCodecError",
    "OutputWriteFailedError",
    "ResourceExhaustedError",
]
