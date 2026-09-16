"""Passive response rendering for the local PSD Timelapse API surface.

Builds transport payloads and the unified error envelope consumed by the
Admin Dashboard contract (``{"error": {"code", "message", "stage"}}``).
This file maps values; it owns no pipeline behavior.
"""

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum
from uuid import UUID

from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
)
from modules.shared.src.system.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.shared.src.system.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RunHandleVO,
    RunResultVO,
    SystemConfigVO,
)


# ─── Block 1: Transport taxonomy ──────────────────────────
class ApiErrorCode(StrEnum):
    """FRD §8 transport identifiers that the System taxonomy does not own."""

    REQUEST_INVALID = "REQUEST_INVALID"
    RUN_NOT_FOUND = "RUN_NOT_FOUND"
    CONTROLLER_ERROR = "CONTROLLER_ERROR"
    UNSUPPORTED_OPERATION = "UNSUPPORTED_OPERATION"


class ApiTransportError(RuntimeError):
    """One API operation that must be answered with a structured envelope."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        stage: PipelineStage | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.stage = stage
        super().__init__(message)


#: How a controller failure becomes an HTTP status, and why the split is drawn
#: where it is (FRD §8, decision 12). ``400`` answers a request the transport
#: must never accept: a path that is a directory, an extension P0 rejects, a
#: destination that resolves outside the managed dirs, malformed JSON. ``409``
#: answers a request that is fine on its own but cannot be honoured right now
#: because a live resource is claimed: a render is active, or the output file
#: another run owns was asked for again. The distinction is what lets a client
#: retry a 409 unchanged and stop sending a 400.
_STATUS_BY_CODE: dict[SystemErrorCode, int] = {
    SystemErrorCode.ACTIVE_JOB_CONFLICT: 409,
    SystemErrorCode.INPUT_MISSING: 400,
    SystemErrorCode.INPUT_UNSUPPORTED: 400,
    SystemErrorCode.CONFIG_INVALID: 400,
    SystemErrorCode.VALIDATION_FAILED: 400,
    SystemErrorCode.OUTPUT_UNAVAILABLE: 409,
}


# ─── Block 2: Error envelope ──────────────────────────────
def status_for_code(code: SystemErrorCode) -> int:
    """Return the HTTP status that preserves existing error semantics."""
    return _STATUS_BY_CODE.get(code, 500)


def error_envelope(
    code: str, message: str, stage: PipelineStage | None = None
) -> dict[str, object]:
    """Serialize one failure into the dashboard error contract."""
    return {
        "error": {
            "code": code,
            "message": message,
            "stage": None if stage is None else stage.value,
        }
    }


def error_envelope_for_status(status_code: int, message: str) -> dict[str, object]:
    """Derive a stable code for framework-generated failures."""
    if status_code == 404:
        code = ApiErrorCode.RUN_NOT_FOUND.value
    elif 400 <= status_code < 500:
        code = ApiErrorCode.REQUEST_INVALID.value
    else:
        code = ApiErrorCode.CONTROLLER_ERROR.value
    return error_envelope(code, message, None)


def unexpected_error_message(detail: str, hosted: bool, request_id: str = "") -> str:
    """Return the text an unmapped failure may show a client (E5).

    The local profile is the developer's own machine, so the raw exception text
    is the fastest route to the defect. Once the operator has approved serving
    beyond loopback, the same string can carry absolute paths and library
    internals to strangers; the correlation identifier below keeps the response
    useful while ``str(exc)`` stays in the app log.
    """
    if not hosted:
        return detail
    return f"Internal error {request_id or 'no-request-id'}"


def transport_error(exc: SystemControllerError) -> ApiTransportError:
    """Project one controller failure onto the transport error contract."""
    return ApiTransportError(
        status_code=status_for_code(exc.code),
        code=exc.code.value,
        message=exc.message.value,
        stage=exc.stage,
    )


def run_not_found(run_id: str) -> ApiTransportError:
    """Return the not-found failure for an unknown run identifier."""
    return ApiTransportError(
        status_code=404,
        code=ApiErrorCode.RUN_NOT_FOUND.value,
        message=f"No run result for {run_id}",
        stage=None,
    )


def invalid_run_id(run_id: str) -> ApiTransportError:
    """Return the bad-input failure for a malformed run identifier."""
    return ApiTransportError(
        status_code=400,
        code=ApiErrorCode.REQUEST_INVALID.value,
        message=f"invalid run id: {run_id}",
        stage=None,
    )


def parse_run_id(value: str) -> Uuid | None:
    """Parse one path identifier into a run UUID value object."""
    try:
        return Uuid(value=UUID(value))
    except ValueError:
        return None


# ─── Block 3: Success payloads ────────────────────────────
def config_payload(config: SystemConfigVO) -> dict[str, object]:
    """Serialize local System configuration."""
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


def run_handle_payload(handle: RunHandleVO) -> dict[str, object]:
    """Serialize one accepted run handle."""
    return {
        "run_id": str(handle.run_id),
        "state": handle.state.value,
        "input_path": handle.input_path.value,
    }


def progress_payload(snapshot: ProgressSnapshotVO) -> dict[str, object]:
    """Serialize one controller progress snapshot."""
    return {
        "run_id": str(snapshot.run_id),
        "stage": snapshot.progress.stage.value,
        "current": snapshot.progress.current,
        "total": snapshot.progress.total,
        "percent": snapshot.percent,
        "message": snapshot.message.value,
    }


def run_result_payload(result: RunResultVO) -> dict[str, object]:
    """Serialize terminal run evidence."""
    return {
        "run_id": str(result.run_id),
        "state": result.state.value,
        "input_path": result.input_path.value,
        "video_path": None if result.video_path is None else result.video_path.value,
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


def state_payload(
    stage: PipelineStage, run_id: Uuid, terminal: bool
) -> dict[str, object]:
    """Serialize the controller's current state for the stream's ``state`` event.

    FRD § 3.1: the event carries the run identifier, the controller state, and
    the in-flight stage. ``stage`` is null once the run is terminal, because no
    stage is active any more and the terminal ``state`` speaks for itself.
    """
    return {
        "run_id": str(run_id),
        "state": stage.value,
        "stage": None if terminal else stage.value,
    }


def inspect_payload(
    info: PsdInfoVO,
    layers: Sequence[LayerVO],
    classifications: Sequence[LayerClassificationVO],
) -> dict[str, object]:
    """Serialize one Scripting validation result for the frontend."""
    return {
        "valid": True,
        "summary": {
            "has_layers": info.has_layers,
            "width": info.width,
            "height": info.height,
            "layer_count": info.layer_count,
            "top_level_count": info.top_level_count,
        },
        "layer_count": len(layers),
        "layers": [
            {
                "name": layer.display_name,
                "classification": classification.category,
                "reveal_style": classification.reveal_style.value,
                "bounds": {
                    "x": layer.bounds.x,
                    "y": layer.bounds.y,
                    "width": layer.bounds.width,
                    "height": layer.bounds.height,
                },
                "visible": layer.is_visible,
            }
            for layer, classification in zip(layers, classifications, strict=False)
        ],
    }


def output_meta_payload(
    state: PipelineStage,
    video_path: str | None,
    size_bytes: int | None,
) -> dict[str, object]:
    """Serialize output availability so the dashboard can gate download."""
    return {
        "available": video_path is not None and size_bytes is not None,
        "video_path": video_path,
        "size_bytes": size_bytes,
        "state": state.value,
    }


__all__ = [
    "ApiErrorCode",
    "ApiTransportError",
    "config_payload",
    "error_envelope",
    "error_envelope_for_status",
    "inspect_payload",
    "invalid_run_id",
    "output_meta_payload",
    "parse_run_id",
    "progress_payload",
    "run_handle_payload",
    "run_not_found",
    "run_result_payload",
    "state_payload",
    "status_for_code",
    "transport_error",
]
