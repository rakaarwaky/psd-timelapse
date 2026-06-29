"""Goal: PSD parsing errors — file access, format, size, parse failures."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

# Cross-domain imports
from src.domain.Base.Base_event_types import (
    ErrorCategory,
    ErrorMessage,
    ErrorContext,
    JobId,
    Filename,
    FileSize,
)
from src.taxonomy._01_value_objects.Core_Primitives import Uuid
from src.domain.Base.Base_error import RecoverableError, FatalError


# ── PSD Parse Error Category ──


class PSDParseErrorCategory:
    """PSD parsing error category constants."""

    FILE_NOT_FOUND = "psd.file_not_found"
    FILE_TOO_LARGE = "psd.file_too_large"
    UNSUPPORTED_FORMAT = "psd.unsupported_format"
    CORRUPTED_FILE = "psd.corrupted_file"
    PARSE_FAILED = "psd.parse_failed"
    LAYER_EXTRACTION_FAILED = "psd.layer_extraction_failed"
    TIMEOUT = "psd.timeout"


# ── File Not Found Error ──


@dataclass(frozen=True)
class PSDFileNotFoundError(FatalError):
    """PSD file does not exist at specified path."""

    filename: Filename = field(default_factory=lambda: Filename(""))

    @staticmethod
    def create(
        filename: Filename, context: Optional[ErrorContext] = None
    ) -> "PSDFileNotFoundError":
        return PSDFileNotFoundError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.FILE_NOT_FOUND),
            message=ErrorMessage(f"PSD file not found: {filename.value}"),
            context=context or ErrorContext(data={"filename": filename.value}),
            filename=filename,
        )


# ── File Too Large Error ──


@dataclass(frozen=True)
class PSDFileTooLargeError(FatalError):
    """PSD file exceeds maximum allowed size."""

    file_size: FileSize = field(default_factory=lambda: FileSize(0))
    max_size: FileSize = field(default_factory=lambda: FileSize(0))

    @staticmethod
    def create(file_size: FileSize, max_size: FileSize) -> "PSDFileTooLargeError":
        return PSDFileTooLargeError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.FILE_TOO_LARGE),
            message=ErrorMessage(
                f"File size {file_size.megabytes:.1f}MB exceeds limit {max_size.megabytes:.1f}MB"
            ),
            context=ErrorContext(
                data={
                    "file_size_bytes": file_size.value,
                    "max_size_bytes": max_size.value,
                }
            ),
            file_size=file_size,
            max_size=max_size,
        )


# ── Unsupported Format Error ──


@dataclass(frozen=True)
class UnsupportedFormatError(FatalError):
    """File format is not supported for PSD processing."""

    filename: Filename = field(default_factory=lambda: Filename(""))
    detected_format: str = ""

    @staticmethod
    def create(filename: Filename, detected_format: str) -> "UnsupportedFormatError":
        return UnsupportedFormatError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.UNSUPPORTED_FORMAT),
            message=ErrorMessage(f"Unsupported file format: {detected_format}"),
            context=ErrorContext(
                data={
                    "filename": filename.value,
                    "format": detected_format,
                }
            ),
            filename=filename,
            detected_format=detected_format,
        )


# ── Parse Failed Error ──


@dataclass(frozen=True)
class PSDParseFailedError(RecoverableError):
    """PSD parsing failed due to internal error."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    original_exception: Optional[str] = None

    @staticmethod
    def create(
        job_id: JobId, original_exception: Optional[str] = None
    ) -> "PSDParseFailedError":
        return PSDParseFailedError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.PARSE_FAILED),
            message=ErrorMessage(f"Failed to parse PSD for job {job_id.value}"),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "original_exception": original_exception,
                }
            ),
            job_id=job_id,
            original_exception=original_exception,
        )


# ── Layer Extraction Failed Error ──


@dataclass(frozen=True)
class LayerExtractionFailedError(RecoverableError):
    """Failed to extract layers from PSD."""

    job_id: JobId = field(default_factory=lambda: JobId(""))

    @staticmethod
    def create(job_id: JobId) -> "LayerExtractionFailedError":
        return LayerExtractionFailedError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.LAYER_EXTRACTION_FAILED),
            message=ErrorMessage(f"Failed to extract layers for job {job_id.value}"),
            context=ErrorContext(data={"job_id": job_id.value}),
            job_id=job_id,
        )


# ── Timeout Error ──


@dataclass(frozen=True)
class PSDParseTimeoutError(RecoverableError):
    """PSD parsing timed out."""

    job_id: JobId = field(default_factory=lambda: JobId(""))
    timeout_seconds: float = 0.0

    @staticmethod
    def create(job_id: JobId, timeout_seconds: float) -> "PSDParseTimeoutError":
        return PSDParseTimeoutError(
            error_id=Uuid(),
            category=ErrorCategory(PSDParseErrorCategory.TIMEOUT),
            message=ErrorMessage(
                f"PSD parsing timed out after {timeout_seconds:.0f}s for job {job_id.value}"
            ),
            context=ErrorContext(
                data={
                    "job_id": job_id.value,
                    "timeout_seconds": timeout_seconds,
                }
            ),
            job_id=job_id,
            timeout_seconds=timeout_seconds,
        )


__all__ = [
    "PSDParseErrorCategory",
    "PSDFileNotFoundError",
    "PSDFileTooLargeError",
    "UnsupportedFormatError",
    "PSDParseFailedError",
    "LayerExtractionFailedError",
    "PSDParseTimeoutError",
]
