"""Upload operation of the local PSD Timelapse API surface.

Accepts a multipart PSD file, validates it, and saves it to the workspace
directory. Returns the server-side path for downstream render operations.
"""

from __future__ import annotations

import io
import logging
import uuid
from pathlib import Path
from typing import BinaryIO

from fastapi import APIRouter, Request, UploadFile

from modules.api.src.surface_api_auth_controller import (
    authorize_mutating_request,
)
from modules.api.src.surface_api_response_view import ApiTransportError
from modules.api.src.surface_api_schema_view import (
    UploadResponse,
    error_responses,
)
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.system.contract_system_aggregate import ISystemAggregate
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode
from modules.shared.src.system.taxonomy_system_vo import (
    SystemOperationVO,
    SystemRequestVO,
)

_LOGGER = logging.getLogger(LOGGER_NAME)

#: Hard cap on the bytes the server will read while streaming an upload.
#: The multipart ``Content-Length`` and the client-reported file size are both
#: caller-controlled, so the only cap the server can actually enforce is the
#: number of bytes it has read from the request body. This is that cap:
#: the same 500 MB limit the client-side validator uses, read out of the
#: stream in chunks and aborted the moment the counter would exceed it.
MAX_UPLOAD_BYTES = 500 * 1024 * 1024

#: Read size for the streaming cap; 1 MiB keeps the counter accurate at
#: chunk granularity without pinning a large buffer per request.
_UPLOAD_CHUNK_SIZE = 1024 * 1024

#: Magic bytes that start every valid PSD file.
_PSD_MAGIC = b"8BPS"


class UploadController:
    """Expose PSD upload as one transport operation."""

    def __init__(self, orchestrator: ISystemAggregate) -> None:
        self._orchestrator = orchestrator

    def register(self, router: APIRouter) -> None:
        """Mount the upload route on the API router."""
        router.add_api_route(
            "/upload",
            self.upload_file,
            methods=["POST"],
            response_model=UploadResponse,
            responses=error_responses(400, 500),
        )

    def upload_file(self, file: UploadFile, http: Request) -> dict[str, str]:
        """Accept one multipart PSD file and return its server-side path."""
        authorize_mutating_request(http)
        filename = file.filename or ""
        if not filename.lower().endswith(".psd"):
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_UNSUPPORTED.value,
                message=f"Only .psd files can be uploaded: {filename}",
                stage=PipelineStage.VALIDATING,
            )

        # Stream the body into a buffer with a hard byte cap. The multipart
        # Content-Length and the client's reported file size are both
        # caller-controlled and must not be trusted: the server enforces the
        # cap itself, chunk by chunk, and aborts before the read would
        # exceed MAX_UPLOAD_BYTES.
        buffered: BinaryIO = _read_bounded_stream(file.file, MAX_UPLOAD_BYTES, filename)

        # Rewind the buffered stream to its start, verify the magic bytes,
        # then copy the whole body to the destination. The stream already
        # fits in memory under the cap, so a simple read preserves the
        # exact byte count without re-streaming the request.
        buffered.seek(0)
        head = buffered.read(4)
        if len(head) < 4 or head[:4] != _PSD_MAGIC:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=(
                    f"File {filename} is not a valid PSD — expected magic bytes 8BPS"
                ),
                stage=PipelineStage.VALIDATING,
            )

        config_response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LOAD_CONFIG)
        )
        if config_response.config is None:
            raise ApiTransportError(
                status_code=500,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message="Configuration not available for upload",
                stage=PipelineStage.VALIDATING,
            )
        config = config_response.config
        upload_dir = Path(config.workspace_dir.value) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        saved_name = f"{uuid.uuid4()}.psd"
        saved_path = upload_dir / saved_name

        buffered.seek(0)
        with open(saved_path, "wb") as dest:
            dest.write(buffered.read())

        _LOGGER.info(
            "upload-received: filename=%s saved=%s size=%d",
            filename,
            saved_path,
            saved_path.stat().st_size,
        )
        return {"path": str(saved_path.resolve())}


def _read_bounded_stream(source: BinaryIO, max_bytes: int, filename: str) -> io.BytesIO:
    """Read ``source`` into a memory buffer, aborting past ``max_bytes``.

    The multipart ``Content-Length`` and the client-reported file size are
    caller-controlled, so a cap on them is not an actual cap: a client can
    lie about either. The only hard limit the server enforces is the number
    of bytes it actually reads from the request body. This helper reads in
    chunks and raises ``ApiTransportError`` the moment the byte counter
    would exceed ``max_bytes``, so an oversized body never lands on disk.
    """
    buffered = io.BytesIO()
    total = 0
    while True:
        chunk = source.read(_UPLOAD_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=(
                    f"PSD file is too large (max {max_bytes // (1024 * 1024)} MB): "
                    f"{filename}"
                ),
                stage=PipelineStage.VALIDATING,
            )
        buffered.write(chunk)
    return buffered


__all__ = ["MAX_UPLOAD_BYTES", "UploadController"]
