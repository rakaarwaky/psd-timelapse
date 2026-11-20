"""Upload operation of the local PSD Timelapse API surface.

Accepts a multipart PSD file, validates it, and saves it to the workspace
directory. Returns the server-side path for downstream render operations.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile

from modules.api.src.surface_api_response_view import ApiTransportError
from modules.api.src.surface_api_schema_view import (
    UploadResponse,
    error_responses,
)
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.system.contract_system_aggregate import ISystemAggregate
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode

_LOGGER = logging.getLogger(LOGGER_NAME)

#: Maximum PSD file size: 500 MB.
MAX_PSD_FILE_SIZE_BYTES = 500 * 1024 * 1024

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

    async def upload_file(self, file: UploadFile) -> dict[str, str]:
        """Accept one multipart PSD file and return its server-side path."""
        filename = file.filename or ""
        if not filename.lower().endswith(".psd"):
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_UNSUPPORTED.value,
                message=f"Only .psd files can be uploaded: {filename}",
                stage=PipelineStage.VALIDATING,
            )
        if file.size is not None and file.size > MAX_PSD_FILE_SIZE_BYTES:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=(
                    f"PSD file exceeds {MAX_PSD_FILE_SIZE_BYTES} bytes: {filename}"
                ),
                stage=PipelineStage.VALIDATING,
            )

        # Read the first chunk to validate magic bytes before streaming the rest.
        head = await file.read(4)
        if len(head) < 4 or head[:4] != _PSD_MAGIC:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=f"File {filename} is not a valid PSD (bad magic bytes)",
                stage=PipelineStage.VALIDATING,
            )

        config = self._orchestrator.load_config()
        upload_dir = Path(config.workspace_dir.value) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        saved_name = f"{uuid.uuid4()}.psd"
        saved_path = upload_dir / saved_name

        # Read the remaining bytes async, then write them synchronously off-thread.
        chunks = [head]
        while chunk := await file.read(1024 * 1024):
            chunks.append(chunk)

        def _write_file() -> None:
            with open(saved_path, "wb") as dest:
                dest.writelines(chunks)

        await asyncio.to_thread(_write_file)

        _LOGGER.info(
            "upload-received: filename=%s saved=%s size=%d",
            filename,
            saved_path,
            saved_path.stat().st_size,
        )
        return {"path": str(saved_path.resolve())}


__all__ = ["MAX_PSD_FILE_SIZE_BYTES", "UploadController"]
