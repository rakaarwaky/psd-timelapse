"""Output retrieval of the local PSD Timelapse API surface.

Exposes completed run artifacts as local download metadata and one MP4
download, never a fabricated link, per FRD §FR-006.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from modules.api.src.surface_api_response_view import (
    ApiTransportError,
    invalid_run_id,
    output_meta_payload,
    parse_run_id,
    run_not_found,
)
from modules.api.src.surface_api_schema_view import (
    OutputMetaResponse,
    error_responses,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode
from modules.shared.src.system.taxonomy_system_vo import (
    RunResultVO,
    SystemOperationVO,
    SystemRequestVO,
)


class OutputController:
    """Expose one run's rendered MP4 through the local transport."""

    def __init__(self, orchestrator: ISystemAggregate) -> None:
        self._orchestrator = orchestrator

    def register(self, router: APIRouter) -> None:
        """Mount the output routes on the API router.

        Status semantics, so the dashboard can branch without parsing text:
        ``200`` on ``/output/meta`` always reports availability (``available``
        is false for a run that has no artifact yet); ``409`` on ``/output``
        means the run ended without one (FAILED/CANCELLED), and ``404`` means
        either the run is unknown or a completed file has since been deleted.
        """
        router.add_api_route(
            "/renders/{run_id}/output",
            self.download_output,
            methods=["GET"],
            response_class=FileResponse,
            responses={
                200: {
                    "content": {
                        "video/mp4": {"schema": {"type": "string", "format": "binary"}}
                    },
                    "description": "The rendered MP4",
                },
                **error_responses(400, 404, 409),
            },
        )
        router.add_api_route(
            "/renders/{run_id}/output/meta",
            self.output_meta,
            methods=["GET"],
            response_model=OutputMetaResponse,
            responses=error_responses(400, 404),
        )

    def output_meta(self, run_id: str) -> dict[str, object]:
        """Report whether one run's output can be downloaded yet."""
        result = self._result_for(run_id)
        ready = _ready_output(result)
        declared = None if result.video_path is None else result.video_path.value
        return output_meta_payload(
            state=result.state,
            video_path=declared if result.completed else None,
            size_bytes=None if ready is None else ready.stat().st_size,
        )

    def download_output(self, run_id: str) -> FileResponse:
        """Stream the completed run's MP4, or fail with a structured error."""
        result = self._result_for(run_id)
        ready = _ready_output(result)
        if ready is None:
            raise _unavailable(result)
        return FileResponse(
            path=str(ready), media_type="video/mp4", filename=ready.name
        )

    def _result_for(self, run_id: str) -> RunResultVO:
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        result_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_RUN_RESULT,
                run_id=identifier,
            )
        )
        result = result_response.result
        if result is None:
            raise run_not_found(run_id)
        return result


def _ready_output(result: RunResultVO) -> Path | None:
    """Return the completed run's MP4 only when it exists on disk."""
    if not result.completed or result.video_path is None:
        return None
    path = Path(result.video_path.value)
    return path if path.is_file() else None


def _unavailable(result: RunResultVO) -> ApiTransportError:
    """Build the output-unavailable failure without leaking a download link."""
    if not result.completed:
        return ApiTransportError(
            status_code=409,
            code=SystemErrorCode.OUTPUT_UNAVAILABLE.value,
            message=(
                "Output is available only for completed runs; "
                f"this run is {result.state.value}"
            ),
            stage=result.state,
        )
    declared = "" if result.video_path is None else result.video_path.value
    return ApiTransportError(
        status_code=404,
        code=SystemErrorCode.OUTPUT_UNAVAILABLE.value,
        message=f"Completed output file is missing: {declared}",
        stage=result.state,
    )


__all__ = ["OutputController"]
