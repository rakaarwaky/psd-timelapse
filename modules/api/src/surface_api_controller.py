"""FastAPI surface for the local PSD Timelapse transport boundary.

Delegates every operation to the System controller aggregate and the
Scripting aggregate. It mirrors controller state without duplicating state
logic, per PRD P1.3, and answers every failure with the dashboard error
envelope (FRD §FR-001).
"""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware

from modules.api.src.surface_api_inspect_controller import InspectController
from modules.api.src.surface_api_output_controller import OutputController
from modules.api.src.surface_api_response_view import (
    ApiErrorCode,
    ApiTransportError,
    config_payload,
    error_envelope,
    error_envelope_for_status,
    invalid_run_id,
    parse_run_id,
    progress_payload,
    run_handle_payload,
    run_not_found,
    run_result_payload,
    transport_error,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.taxonomy_system_error import SystemControllerError
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO

_LOOPBACK_ORIGIN_REGEX = r"https?://(localhost|127\.0\.0\.1)(:\d+)?"


class StartRenderRequest(BaseModel):
    """Local PSD render request accepted by the API surface."""

    input_path: str = Field(..., description="Path to the input .psd file")
    output_path: str | None = Field(
        None, description="Optional local MP4 output path"
    )

class ApiController:
    """Expose the System aggregate as a local HTTP transport boundary."""

    def __init__(
        self, orchestrator: SystemAggregate, scripting: ScriptingAggregate
    ) -> None:
        self._orchestrator = orchestrator
        self.router = APIRouter(prefix="/api")
        self._register_routes()
        InspectController(scripting).register(self.router)
        self._output = OutputController(orchestrator)
        self._output.register(self.router)
        self.app = FastAPI(title="PSD Timelapse API", version="0.1.0")
        self.app.include_router(self.router)
        self._install_error_handlers()
        configured = os.environ.get("PSD_API_CORS_ORIGINS", "").strip()
        origin_kwargs: dict[str, object] = (
            {"allow_origin_regex": _LOOPBACK_ORIGIN_REGEX}
            if not configured
            else {"allow_origins": [o.strip() for o in configured.split(",") if o.strip()]}
        )
        self.app.add_middleware(
            CORSMiddleware,
            **origin_kwargs,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )

    def _register_routes(self) -> None:
        self.router.add_api_route("/health", self.health, methods=["GET"])
        self.router.add_api_route("/config", self.get_config, methods=["GET"])
        self.router.add_api_route("/renders", self.start_render, methods=["POST"])
        self.router.add_api_route(
            "/renders/{run_id}", self.get_result, methods=["GET"]
        )
        self.router.add_api_route(
            "/renders/{run_id}/progress", self.get_progress, methods=["GET"]
        )
        self.router.add_api_route(
            "/renders/{run_id}/cancel", self.cancel_render, methods=["POST"]
        )
        self.router.add_api_route(
            "/renders/{run_id}/retry", self.retry_render, methods=["POST"]
        )

    def _install_error_handlers(self) -> None:
        self.app.add_exception_handler(ApiTransportError, _handle_transport_error)
        self.app.add_exception_handler(
            StarletteHTTPException, _handle_http_error
        )
        self.app.add_exception_handler(
            RequestValidationError, _handle_validation_error
        )
        self.app.add_exception_handler(Exception, _handle_unexpected_error)

    def health(self) -> dict[str, str]:
        """Return service liveness and current controller state."""
        return {
            "status": "ok",
            "state": self._orchestrator.get_state().value,
        }

    def get_config(self) -> dict[str, object]:
        """Return validated local System configuration."""
        return config_payload(self._orchestrator.load_config())

    def start_render(self, request: StartRenderRequest) -> dict[str, object]:
        """Start one render and return its handle."""
        try:
            handle = self._orchestrator.start_render(
                RenderRequestVO(
                    input_path=PsdFilePathVO(value=request.input_path),
                    output_path=_validated_output_path(request.output_path),
                )
            )
        except SystemControllerError as exc:
            raise transport_error(exc) from exc
        return run_handle_payload(handle)

    def get_progress(self, run_id: str) -> dict[str, object]:
        """Return one run's progress snapshot."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        try:
            snapshot = self._orchestrator.get_progress(identifier)
        except KeyError as exc:
            raise run_not_found(run_id) from exc
        except RuntimeError as exc:
            raise _state_error(run_id, exc) from exc
        return progress_payload(snapshot)

    def get_result(self, run_id: str) -> dict[str, object]:
        """Return terminal run evidence, or 404 if not available."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        result = self._orchestrator.get_run_result(identifier)
        if result is None:
            raise run_not_found(run_id)
        return run_result_payload(result)

    def cancel_render(self, run_id: str) -> dict[str, bool]:
        """Request cancellation of one run."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        cancelled = self._orchestrator.cancel_render(identifier)
        return {"cancelled": cancelled.value}

    def retry_render(self, run_id: str) -> dict[str, object]:
        """Retry one terminal run and return its new handle."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        try:
            handle = self._orchestrator.retry_render(identifier)
        except SystemControllerError as exc:
            raise transport_error(exc) from exc
        except KeyError as exc:
            raise run_not_found(run_id) from exc
        return run_handle_payload(handle)

def _validated_output_path(raw: str | None) -> FilePath | None:
    """Reject output destinations the transport must not write blindly (S2)."""
    if raw is None:
        return None
    candidate = Path(raw).expanduser()
    if candidate.suffix.lower() != ".mp4":
        raise ApiTransportError(
            status_code=400,
            code=ApiErrorCode.REQUEST_INVALID.value,
            message=f"output_path must point to an .mp4 file: {raw}",
            stage=None,
        )
    if candidate.is_dir():
        raise ApiTransportError(
            status_code=400,
            code=ApiErrorCode.REQUEST_INVALID.value,
            message=f"output_path must not be a directory: {raw}",
            stage=None,
        )
    return FilePath(value=str(candidate))


def _handle_transport_error(
    request: Request, exc: ApiTransportError
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope(exc.code, exc.message, exc.stage),
    )

def _handle_http_error(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope_for_status(exc.status_code, str(exc.detail)),
    )

def _handle_validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content=error_envelope(
            ApiErrorCode.REQUEST_INVALID.value,
            f"Malformed request payload ({len(exc.errors())} field error(s))",
            None,
        ),
    )

def _handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=error_envelope(
            ApiErrorCode.CONTROLLER_ERROR.value, str(exc), None
        ),
    )

def _state_error(run_id: str, exc: RuntimeError) -> ApiTransportError:
    return ApiTransportError(
        status_code=404,
        code=ApiErrorCode.CONTROLLER_ERROR.value,
        message=f"{run_id}: {exc}",
        stage=None,
    )

__all__ = ["ApiController", "StartRenderRequest"]
