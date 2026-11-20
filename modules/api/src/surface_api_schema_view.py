"""Typed OpenAPI contract for the local PSD Timelapse API surface.

Every route answers with one of these shapes, so ``/openapi.json`` documents the
transport the dashboard actually consumes instead of an untyped 200 per route.
This file declares shapes only: it maps no values, owns no state, and calls no
aggregate, which is why the payload builders stay in
``surface_api_response_view.py`` and this module is the single place the wire
contract is written down.

Status semantics that the shapes alone cannot carry:

* ``400`` — the request itself is unacceptable. A malformed run id, a body
  that fails validation, or an ``output_path`` the transport will not write
  (wrong suffix, an existing directory, or a resolved path outside the managed
  output directories). Nothing was started and nothing was deleted.
* ``404`` — the run identifier is unknown to the controller.
* ``409`` — the request is well formed but collides with controller state: a
  render is already active (``ACTIVE_JOB_CONFLICT``, whichever output path it
  asked for), or the output of a run that is not complete was requested
  (``OUTPUT_UNAVAILABLE``). An in-use ``output_path`` therefore answers ``409``
  through the active-run conflict, never ``400``: the path is legal, the moment
  is not.
* ``500`` — an unexpected controller failure (``CONTROLLER_ERROR``).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

_LOOPBACK_NOTE = (
    "Local profile only: the API binds loopback unless approved for hosting."
)


class ErrorDetail(BaseModel):
    """Inner fields of the dashboard error envelope."""

    code: str = Field(..., description="Machine-readable transport or controller code")
    message: str = Field(..., description="Human-readable failure detail")
    stage: str | None = Field(
        None, description="Pipeline stage the failure was raised in, when known"
    )


class ErrorResponse(BaseModel):
    """The one error envelope every route answers with."""

    error: ErrorDetail


class HealthResponse(BaseModel):
    """Service liveness plus the controller's current stage."""

    status: str
    state: str


class ConfigResponse(BaseModel):
    """Validated local configuration, including the locked output spec."""

    width: int
    height: int
    fps: float
    codec: str
    crf: int
    preset: str
    pixel_format: str
    output_dir: str
    workspace_dir: str
    cleanup_on_failure: bool


class RunHandleResponse(BaseModel):
    """One accepted render and the identity used to poll it."""

    run_id: str
    state: str
    input_path: str


class CancelResponse(BaseModel):
    """Whether a cancellation was pending for the addressed run."""

    cancelled: bool


class ProgressResponse(BaseModel):
    """One monotonic progress snapshot of a run."""

    run_id: str
    stage: str
    current: int
    total: int
    percent: float
    message: str


class RunErrorDetail(ErrorDetail):
    """Terminal run evidence carries the controller code that ended the run."""

    code: str


class RunResultResponse(BaseModel):
    """Terminal evidence for one run, artifact paths included."""

    run_id: str
    state: str
    input_path: str
    video_path: str | None
    scripting_manifest_path: str | None
    animator_manifest_path: str | None
    total_frames: int
    fps: float
    error: RunErrorDetail | None


class RunViewResponse(BaseModel):
    """One polled view of a run: where it is and what it produced.

    ``stage`` is the controller's current stage and ``progress`` the monotonic
    percentage for the run, so the dashboard does not have to poll the progress
    and result endpoints in lockstep. ``output_path`` stays ``null`` until the
    run finished with an artifact, and ``error`` stays ``null`` until it stopped
    with one.
    """

    run_id: str
    stage: str
    progress: float
    output_path: str | None
    error: RunErrorDetail | None


class ListRunsItemResponse(BaseModel):
    """One terminal run in the listing response."""

    run_id: str
    state: str
    input_path: str
    duration_s: float | None


class RunListResponse(BaseModel):
    """Completed/terminal runs, newest first."""

    items: list[ListRunsItemResponse]


class OutputMetaResponse(BaseModel):
    """Download availability for one run's output artifact."""

    available: bool
    video_path: str | None
    size_bytes: int | None
    state: str


class InspectLayerResponse(BaseModel):
    """One inspected layer with its classification and canvas bounds."""

    name: str
    classification: str
    reveal_style: str
    bounds: dict[str, float]
    visible: bool


class InspectResponse(BaseModel):
    """Scripting's verdict on a local PSD, without starting a render."""

    valid: bool
    summary: dict[str, object]
    layer_count: int
    layers: list[InspectLayerResponse]


class UploadResponse(BaseModel):
    """Server-side path of the uploaded PSD."""

    path: str = Field(..., description="Absolute server path of the saved PSD")


def error_responses(*statuses: int) -> dict[int | str, dict[str, object]]:
    """Return the OpenAPI ``responses`` mapping for the given failure statuses.

    Every documented failure body is the same envelope, so routes state which
    codes they can answer with and this builds the schema once.
    """
    document: dict[int | str, dict[str, object]] = {}
    for status in statuses:
        document[status] = {
            "description": _FAILURE_DESCRIPTIONS.get(status, "Structured failure"),
            "content": {
                "application/json": {"schema": ErrorResponse.model_json_schema()}
            },
        }
    return document


_FAILURE_DESCRIPTIONS: dict[int, str] = {
    400: "Malformed request, or an output path the transport will not write",
    404: "Unknown run",
    409: "A render is already active, or the output is not available yet",
    500: "Unexpected controller failure",
}

__all__ = [
    "CancelResponse",
    "ConfigResponse",
    "ErrorDetail",
    "ErrorResponse",
    "HealthResponse",
    "InspectResponse",
    "ListRunsItemResponse",
    "OutputMetaResponse",
    "ProgressResponse",
    "RunErrorDetail",
    "RunHandleResponse",
    "RunListResponse",
    "RunResultResponse",
    "RunViewResponse",
    "UploadResponse",
    "error_responses",
]
