"""FastAPI surface for the local PSD Timelapse transport boundary.

Delegates every operation to the System controller aggregate. It mirrors
controller state without duplicating state logic, per PRD P1.3.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException
from pydantic import BaseModel, Field
from starlette.middleware.cors import CORSMiddleware

from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RenderRequestVO,
    RunHandleVO,
    RunResultVO,
    SystemConfigVO,
)


class StartRenderRequest(BaseModel):
    """Local PSD render request accepted by the API surface."""

    input_path: str = Field(..., description="Path to the input .psd file")
    output_path: str | None = Field(
        None, description="Optional local MP4 output path"
    )


class ApiController:
    """Expose the System aggregate as a local HTTP transport boundary."""

    def __init__(self, orchestrator: SystemAggregate) -> None:
        self._orchestrator = orchestrator
        self.router = APIRouter(prefix="/api")
        self._register_routes()
        self.app = FastAPI(title="PSD Timelapse API", version="0.1.0")
        self.app.include_router(self.router)
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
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

    def health(self) -> dict[str, str]:
        """Return service liveness and current controller state."""
        return {
            "status": "ok",
            "state": self._orchestrator.get_state().value,
        }

    def get_config(self) -> dict[str, object]:
        """Return validated local System configuration."""
        config = self._orchestrator.load_config()
        return _config_to_dict(config)

    def start_render(self, request: StartRenderRequest) -> dict[str, object]:
        """Start one render and return its handle."""
        try:
            handle = self._orchestrator.start_render(
                RenderRequestVO(
                    input_path=PsdFilePathVO(value=request.input_path),
                    output_path=None
                    if request.output_path is None
                    else FilePath(value=request.output_path),
                )
            )
        except SystemControllerError as exc:
            raise _http_error(exc) from exc
        return _run_handle_to_dict(handle)

    def get_progress(self, run_id: str) -> dict[str, object]:
        """Return one run's progress snapshot."""
        try:
            snapshot = self._orchestrator.get_progress(_parse_uuid(run_id))
        except (KeyError, RuntimeError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return _snapshot_to_dict(snapshot)

    def get_result(self, run_id: str) -> dict[str, object]:
        """Return terminal run evidence, or 404 if not available."""
        result = self._orchestrator.get_run_result(_parse_uuid(run_id))
        if result is None:
            raise HTTPException(
                status_code=404, detail="Run result not available"
            )
        return _run_result_to_dict(result)

    def cancel_render(self, run_id: str) -> dict[str, bool]:
        """Request cancellation of one run."""
        cancelled = self._orchestrator.cancel_render(_parse_uuid(run_id))
        return {"cancelled": cancelled.value}

    def retry_render(self, run_id: str) -> dict[str, object]:
        """Retry one terminal run and return its new handle."""
        try:
            handle = self._orchestrator.retry_render(_parse_uuid(run_id))
        except (KeyError, SystemControllerError) as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return _run_handle_to_dict(handle)


def _parse_uuid(value: str) -> Uuid:
    try:
        return Uuid(value=UUID(value))
    except (ValueError, AttributeError) as exc:
        raise HTTPException(status_code=400, detail="invalid run id") from exc


def _http_error(exc: SystemControllerError) -> HTTPException:
    status = {
        SystemErrorCode.ACTIVE_JOB_CONFLICT: 409,
        SystemErrorCode.INPUT_MISSING: 400,
        SystemErrorCode.CONFIG_INVALID: 400,
        SystemErrorCode.VALIDATION_FAILED: 400,
        SystemErrorCode.INPUT_UNSUPPORTED: 400,
    }.get(exc.code, 500)
    return HTTPException(status_code=status, detail=str(exc))


def _config_to_dict(config: SystemConfigVO) -> dict[str, object]:
    return {
        "width": config.output_size.width,
        "height": config.output_size.height,
        "fps": config.frame_rate.fps,
        "codec": config.codec.value,
        "crf": config.crf.value,
        "preset": config.preset.value,
        "pixel_format": config.pixel_format.value,
        "output_dir": config.output_dir.value,
        "workspace_dir": config.workspace_dir.value,
        "cleanup_on_failure": config.cleanup_on_failure,
    }


def _run_handle_to_dict(handle: RunHandleVO) -> dict[str, object]:
    return {
        "run_id": str(handle.run_id),
        "state": handle.state.value,
        "input_path": handle.input_path.value,
    }


def _snapshot_to_dict(snapshot: ProgressSnapshotVO) -> dict[str, object]:
    return {
        "run_id": str(snapshot.run_id),
        "stage": snapshot.progress.stage.value,
        "current": snapshot.progress.current,
        "total": snapshot.progress.total,
        "percent": snapshot.percent,
        "message": snapshot.message.value,
    }


def _run_result_to_dict(result: RunResultVO) -> dict[str, object]:
    return {
        "run_id": str(result.run_id),
        "state": result.state.value,
        "input_path": result.input_path.value,
        "video_path": None
        if result.video_path is None
        else result.video_path.value,
        "scripting_manifest_path": (
            None
            if result.scripting_manifest_path is None
            else result.scripting_manifest_path.value
        ),
        "animator_manifest_path": (
            None
            if result.animator_manifest_path is None
            else result.animator_manifest_path.value
        ),
        "total_frames": result.total_frames.value,
        "fps": result.frame_rate.fps,
        "error": None
        if result.error is None
        else {
            "code": result.error.code.value,
            "message": result.error.message.value,
            "stage": result.error.stage.value,
        },
    }


__all__ = ["ApiController", "StartRenderRequest"]
