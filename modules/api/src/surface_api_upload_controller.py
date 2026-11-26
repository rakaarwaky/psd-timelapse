"""Upload operation of the local PSD Timelapse API surface.

Accepts a multipart PSD file, validates it, and saves it to the workspace
directory. Returns the server-side path for downstream render operations.
"""

from __future__ import annotations

import logging
import shutil
import uuid
from pathlib import Path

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
        if file.size is not None and file.size > MAX_PSD_FILE_SIZE_BYTES:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=(f"PSD file is too large (max 500 MB): {filename}"),
                stage=PipelineStage.VALIDATING,
            )

        # Read magic bytes from the underlying file (positioned at byte 0).
        head = file.file.read(4)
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

        # file.file is positioned at byte 4 after the head read; stream the rest.
        with open(saved_path, "wb") as dest:
            dest.write(head)
            shutil.copyfileobj(file.file, dest)

        _LOGGER.info(
            "upload-received: filename=%s saved=%s size=%d",
            filename,
            saved_path,
            saved_path.stat().st_size,
        )
        return {"path": str(saved_path.resolve())}


__all__ = ["MAX_PSD_FILE_SIZE_BYTES", "UploadController"]
