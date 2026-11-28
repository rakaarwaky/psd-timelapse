"""FastAPI surface for the local PSD Timelapse transport boundary.

Delegates every operation to the System controller aggregate and the
Scripting aggregate. It mirrors controller state without duplicating state
logic, per PRD P1.3, and answers every failure with the dashboard error
envelope (FRD §FR-001).
"""

from __future__ import annotations

import hmac
import logging
from collections.abc import Callable
from pathlib import Path
from typing import cast

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.cors import CORSMiddleware

from modules.api.src.surface_api_auth_controller import (
    authorize_mutating_request,
)
from modules.api.src.surface_api_events_controller import EventsController
from modules.api.src.surface_api_inspect_controller import InspectController
from modules.api.src.surface_api_output_controller import OutputController
from modules.api.src.surface_api_request_controller import RequestController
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
    unexpected_error_message,
)
from modules.api.src.surface_api_run_controller import RunViewController
from modules.api.src.surface_api_schema_view import (
    CancelResponse,
    ConfigResponse,
    HealthResponse,
    ProgressResponse,
    RunHandleResponse,
    RunResultResponse,
    error_responses,
)
from modules.api.src.surface_api_upload_controller import UploadController
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.common.utility_common_auth import (
    configured_auth_token,
    configured_auth_username,
    configured_password_hash,
    login_configured,
    verify_password,
)
from modules.shared.src.common.utility_common_network import (
    extra_cors_origins,
)
from modules.shared.src.common.utility_common_output_policy import (
    ALLOW_ANY_OUTPUT_ENV_VAR,
    any_output_allowed,
    resolve_for_write,
    under_managed_root,
)
from modules.shared.src.common.utility_common_request_context import (
    current_request_id,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_error import SystemControllerError
from modules.shared.src.system.taxonomy_system_utility_vo import (
    LOOPBACK_ORIGIN_REGEX,
    hosted_profile_enabled,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    RenderRequestVO,
    SystemOperationVO,
    SystemRequestVO,
)

#: App logger held by the stdlib manager, configured by the app logging
#: capability through the wiring in the root layer (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    ok: bool


class StartRenderRequest(BaseModel):
    """Local PSD render request accepted by the API surface."""

    input_path: str = Field(..., description="Path to the input .psd file")
    output_path: str | None = Field(None, description="Optional local MP4 output path")


class LoginRequest(BaseModel):
    """Login credentials accepted by the ``/auth/login`` endpoint."""

    username: str = Field(..., description="Login username")
    password: str = Field(..., description="Plaintext password to verify")


class ApiController:
    """Expose the System aggregate as a local HTTP transport boundary."""

    def __init__(
        self,
        orchestrator: ISystemAggregate,
        scripting: ScriptingAggregate,
    ) -> None:
        self._orchestrator = orchestrator
        self.router = APIRouter(prefix="/api")
        self._register_routes()
        InspectController(scripting).register(self.router)
        self._output = OutputController(orchestrator)
        self._output.register(self.router)
        RunViewController(orchestrator).register(self.router)
        EventsController(orchestrator).register(self.router)
        UploadController(orchestrator).register(self.router)
        self.app = FastAPI(title="PSD Timelapse API", version="0.1.0")
        self.app.include_router(self.router)
        self._install_error_handlers()
        # Local profile: loopback origins are always allowed, the configured
        # extras only add to that set, and a wildcard is never installed (S1).
        self.app.add_middleware(RequestController)
        self.app.add_middleware(
            CORSMiddleware,
            allow_origin_regex=LOOPBACK_ORIGIN_REGEX,
            allow_origins=list(extra_cors_origins()),
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )

    def _register_routes(self) -> None:
        self.router.add_api_route(
            "/health",
            self.health,
            methods=["GET"],
            response_model=HealthResponse,
        )
        self.router.add_api_route(
            "/config",
            self.get_config,
            methods=["GET"],
            response_model=ConfigResponse,
        )
        self.router.add_api_route(
            "/auth/login",
            self.login,
            methods=["POST"],
            responses=error_responses(400, 401),
        )
        self.router.add_api_route(
            "/renders",
            self.start_render,
            methods=["POST"],
            response_model=RunHandleResponse,
            responses=error_responses(400, 409, 500),
        )
        self.router.add_api_route(
            "/renders/{run_id}",
            self.get_result,
            methods=["GET"],
            response_model=RunResultResponse,
            responses=error_responses(400, 404, 500),
        )
        self.router.add_api_route(
            "/renders/{run_id}/progress",
            self.get_progress,
            methods=["GET"],
            response_model=ProgressResponse,
            responses=error_responses(400, 404, 500),
        )
        self.router.add_api_route(
            "/renders/{run_id}/cancel",
            self.cancel_render,
            methods=["POST"],
            response_model=CancelResponse,
            responses=error_responses(400, 404),
        )
        self.router.add_api_route(
            "/auth/login",
            self.login,
            methods=["POST"],
            response_model=LoginResponse,
        )
        self.router.add_api_route(
            "/renders/{run_id}/retry",
            self.retry_render,
            methods=["POST"],
            response_model=RunHandleResponse,
            responses=error_responses(400, 404, 409),
        )

    def _install_error_handlers(self) -> None:
        # Starlette dispatches each handler only for the exception type keyed
        # at registration, so the narrow ``exc`` parameter is correct at
        # runtime even though ``add_exception_handler`` is typed for the base
        # ``Exception``. The cast states that invariant; it is not a suppression.
        self.app.add_exception_handler(
            ApiTransportError,
            cast(_StarletteRequestHandler, _handle_transport_error),
        )
        self.app.add_exception_handler(
            StarletteHTTPException,
            cast(_StarletteRequestHandler, _handle_http_error),
        )
        self.app.add_exception_handler(
            RequestValidationError,
            cast(_StarletteRequestHandler, _handle_validation_error),
        )
        self.app.add_exception_handler(Exception, _handle_unexpected_error)

    def health(self) -> dict[str, str]:
        """Return service liveness and current controller state."""
        response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.GET_STATE)
        )
        state = response.state
        return {
            "status": "ok",
            "state": state.value if state is not None else "idle",
        }

    def login(self, request: LoginRequest) -> dict[str, str]:
        """Validate username + password and return a bearer token.

        Returns 401 when credentials are wrong. Returns 400 when login is
        not configured (env vars missing). The token is the configured
        ``PSD_API_AUTH_TOKEN`` — the same token the mutating-route guard
        checks — so a successful login unlocks every mutating route.
        Login itself is public (no bearer required).
        """
        if not login_configured():
            raise ApiTransportError(
                status_code=400,
                code=ApiErrorCode.REQUEST_INVALID.value,
                message="Login is not configured (PSD_AUTH_USERNAME / PSD_AUTH_PASSWORD_HASH)",
                stage=None,
            )
        expected_user = configured_auth_username()
        stored_hash = configured_password_hash()
        # Always run verify to keep timing uniform whether or not username matches.
        password_ok = verify_password(request.password, stored_hash)
        username_ok = hmac.compare_digest(
            expected_user.encode("utf-8"), request.username.encode("utf-8")
        )
        if not (username_ok and password_ok):
            raise ApiTransportError(
                status_code=401,
                code=ApiErrorCode.REQUEST_INVALID.value,
                message="Invalid credentials",
                stage=None,
            )
        token = configured_auth_token()
        return {"token": token, "token_type": "bearer"}  # nosec B105 — OAuth bearer type constant, not a password

    def get_config(self) -> dict[str, object]:
        """Return validated local System configuration."""
        response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LOAD_CONFIG)
        )
        if response.config is None:
            raise SystemControllerError(
                SystemControllerError.__dataclass_fields__["code"].default,
                MessageVO(value="Configuration not available"),
            )
        return config_payload(response.config)

    def start_render(
        self, request: StartRenderRequest, http: Request
    ) -> dict[str, object]:
        """Start one render and return its handle."""
        authorize_mutating_request(http)
        try:
            response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.START_RENDER,
                    request=RenderRequestVO(
                        input_path=PsdFilePathVO(value=request.input_path),
                        output_path=_validated_output_path(
                            request.output_path, self._managed_output_dirs()
                        ),
                    ),
                )
            )
            if response.handle is None:
                raise SystemControllerError(
                    SystemControllerError.__dataclass_fields__["code"].default,
                    MessageVO(value="Render did not return a handle"),
                )
            return run_handle_payload(response.handle)
        except SystemControllerError as exc:
            raise transport_error(exc) from exc

    def login(self, request: LoginRequest) -> dict[str, object]:
        from modules.shared.src.common.utility_common_account import verify_login

        if not verify_login(request.username, request.password):
            raise ApiTransportError(
                status_code=401,
                code=ApiErrorCode.REQUEST_INVALID.value,
                message="invalid credentials",
                stage=None,
            )
        return {"ok": True}

    def _managed_output_dirs(self) -> tuple[Path, ...]:
        """Return the directories this transport is allowed to write into."""
        response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LOAD_CONFIG)
        )
        if response.config is None:
            return (XDGPaths.data_dir(),)
        return (
            Path(response.config.output_dir.value),
            Path(response.config.workspace_dir.value),
            XDGPaths.data_dir(),
        )

    def get_progress(self, run_id: str) -> dict[str, object]:
        """Return one run's progress snapshot."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        try:
            response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_PROGRESS,
                    run_id=identifier,
                )
            )
            if response.progress is None:
                raise KeyError(f"Unknown render run: {identifier}")
            return progress_payload(response.progress)
        except KeyError as exc:
            raise run_not_found(run_id) from exc
        except RuntimeError as exc:
            raise _state_error(run_id, exc) from exc

    def get_result(self, run_id: str) -> dict[str, object]:
        """Return terminal run evidence, or 404 if not available."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_RUN_RESULT,
                run_id=identifier,
            )
        )
        result = response.result
        if result is None:
            raise run_not_found(run_id)
        return run_result_payload(result)

    def cancel_render(self, run_id: str) -> dict[str, bool]:
        """Request cancellation of one run."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.CANCEL_RENDER,
                run_id=identifier,
            )
        )
        return {"cancelled": response.cancelled}

    def retry_render(self, run_id: str) -> dict[str, object]:
        """Retry one terminal run and return its new handle."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        try:
            response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.RETRY_RENDER,
                    run_id=identifier,
                )
            )
            if response.handle is None:
                raise KeyError(f"Unknown render run: {run_id}")
            return run_handle_payload(response.handle)
        except SystemControllerError as exc:
            raise transport_error(exc) from exc
        except KeyError as exc:
            raise run_not_found(run_id) from exc


def _validated_output_path(
    raw: str | None, managed_dirs: tuple[Path, ...] = ()
) -> FilePath | None:
    """Reject output destinations the transport must not write blindly (S2).

    The encoder deletes whatever already sits at the path it is handed, so an
    unauthenticated local API must not accept an arbitrary one. A rejected path
    answers ``400`` with the reason; the transport never quietly substitutes a
    different destination, because a caller that asked for ``/etc/passwd`` and
    got a file in the data dir would learn the wrong thing from the result.
    An accepted path is handed on resolved, so the location the writer uses is
    the location that was actually checked.
    """
    if raw is None:
        return None
    candidate = Path(raw).expanduser()
    if candidate.suffix.lower() != ".mp4":
        raise _rejected_output_path(raw, "must point to an .mp4 file")
    resolved = resolve_for_write(candidate)
    if resolved.is_dir() or candidate.is_dir():
        raise _rejected_output_path(raw, "must not be a directory")
    if any_output_allowed() or under_managed_root(resolved, managed_dirs) is not None:
        # Hand on the resolved path, not the name that was checked: otherwise a
        # symlink swapped in between validation and the writer decides where
        # the encoder deletes and writes (TOCTOU).
        return FilePath(value=str(resolved))
    names = ", ".join(str(managed) for managed in managed_dirs)
    raise ApiTransportError(
        status_code=400,
        code=ApiErrorCode.REQUEST_INVALID.value,
        message=(
            f"output_path resolves outside the managed output directories: "
            f"{raw} -> {resolved} (allowed under: {names}; set "
            f"{ALLOW_ANY_OUTPUT_ENV_VAR}=1 to override)"
        ),
        stage=None,
    )


def _rejected_output_path(raw: str, reason: str) -> ApiTransportError:
    return ApiTransportError(
        status_code=400,
        code=ApiErrorCode.REQUEST_INVALID.value,
        message=f"output_path {reason}: {raw}",
        stage=None,
    )


_StarletteRequestHandler = Callable[[Request, Exception], JSONResponse]


def _handle_transport_error(request: Request, exc: ApiTransportError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_envelope(exc.code, exc.message, exc.stage),
    )


def _handle_http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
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
    """Answer an unmapped failure, hiding internals once the API is hosted (E5)."""
    _LOGGER.error("unhandled-api-error: %s", exc, exc_info=exc)
    return JSONResponse(
        status_code=500,
        content=error_envelope(
            ApiErrorCode.CONTROLLER_ERROR.value,
            unexpected_error_message(
                str(exc),
                hosted=hosted_profile_enabled(),
                request_id=current_request_id(),
            ),
            None,
        ),
    )


def _state_error(run_id: str, exc: RuntimeError) -> ApiTransportError:
    return ApiTransportError(
        status_code=404,
        code=ApiErrorCode.CONTROLLER_ERROR.value,
        message=f"{run_id}: {exc}",
        stage=None,
    )


__all__ = ["ApiController", "LoginRequest", "StartRenderRequest"]
