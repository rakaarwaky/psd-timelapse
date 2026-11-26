"""Inspect operation of the local PSD Timelapse API surface.

Transports Scripting validation without starting a render or touching
controller state, per FRD §FR-002.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from modules.api.src.surface_api_auth_controller import (
    authorize_mutating_request,
)
from modules.api.src.surface_api_response_view import (
    ApiTransportError,
    inspect_payload,
)
from modules.api.src.surface_api_schema_view import (
    InspectResponse,
    error_responses,
)
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.common.utility_common_auth import has_parent_traversal
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
)
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode


class InspectRequest(BaseModel):
    """Local PSD inspection request accepted by the API surface."""

    input_path: str = Field(..., description="Path to the local .psd file")


class InspectController:
    """Expose Scripting input validation as one transport operation."""

    def __init__(self, scripting: ScriptingAggregate) -> None:
        self._scripting = scripting

    def register(self, router: APIRouter) -> None:
        """Mount the inspect route on the API router."""
        router.add_api_route(
            "/inspect",
            self.inspect_input,
            methods=["POST"],
            response_model=InspectResponse,
            responses=error_responses(400, 500),
        )

    def inspect_input(
        self, request: InspectRequest, http: Request
    ) -> dict[str, object]:
        """Validate one local PSD and transport the Scripting result."""
        authorize_mutating_request(http)
        if has_parent_traversal(request.input_path):
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_UNSUPPORTED.value,
                message="input_path must not contain '..' parent-directory segments",
                stage=PipelineStage.VALIDATING,
            )
        path = Path(request.input_path)
        if path.suffix.lower() != ".psd":
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_UNSUPPORTED.value,
                message=f"Only .psd input is supported: {path}",
                stage=PipelineStage.VALIDATING,
            )
        if not path.is_file():
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_MISSING.value,
                message=f"PSD file not found: {path}",
                stage=PipelineStage.VALIDATING,
            )
        source = PsdFilePathVO(value=str(path))
        try:
            info_resp = self._scripting.execute(
                ScriptingRequestVO(
                    operation=ScriptingOperationVO.VALIDATE_PSD, psd_path=source
                )
            )
            layers_resp = self._scripting.execute(
                ScriptingRequestVO(
                    operation=ScriptingOperationVO.PARSE_PSD, psd_path=source
                )
            )
            cls_resp = self._scripting.execute(
                ScriptingRequestVO(
                    operation=ScriptingOperationVO.CLASSIFY_LAYERS,
                    layers=cast(list[LayerVO], layers_resp.layers),
                )
            )
            info = cast(PsdInfoVO, info_resp.psd_info)
            layers = cast(list[LayerVO], layers_resp.layers)
            classifications = cast(
                list[LayerClassificationVO], cls_resp.classifications
            )
        except OSError as exc:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.INPUT_MISSING.value,
                message=str(exc),
                stage=PipelineStage.VALIDATING,
            ) from exc
        except ValueError as exc:
            raise ApiTransportError(
                status_code=400,
                code=SystemErrorCode.VALIDATION_FAILED.value,
                message=str(exc),
                stage=PipelineStage.VALIDATING,
            ) from exc
        return inspect_payload(info, layers, classifications)


__all__ = ["InspectController", "InspectRequest"]
