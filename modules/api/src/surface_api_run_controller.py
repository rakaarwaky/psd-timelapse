"""Single polled run view for the local PSD Timelapse API surface.

``GET /api/renders/{run_id}/view`` answers where a run is, how far it got, and
what it produced, so a dashboard ticks once per poll instead of reconciling the
progress and result endpoints itself. The view reads through the System
aggregate contract only: it starts, cancels and changes nothing, and it never
reaches into controller internals.
"""

from __future__ import annotations

from fastapi import APIRouter

from modules.api.src.surface_api_response_view import (
    invalid_run_id,
    parse_run_id,
    run_not_found,
)
from modules.api.src.surface_api_schema_view import (
    ListRunsItemResponse,
    RunListResponse,
    RunViewResponse,
    error_responses,
)
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_vo import (
    ListRunsItemVO,
    ProgressSnapshotVO,
    RunResultVO,
    SystemOperationVO,
    SystemRequestVO,
)


class RunViewController:
    """Expose one combined view of a run's state, progress, and evidence."""

    def __init__(self, orchestrator: ISystemAggregate) -> None:
        self._orchestrator = orchestrator

    def register(self, router: APIRouter) -> None:
        """Mount the run routes on the API router."""
        router.add_api_route(
            "/renders",
            self.list_runs,
            methods=["GET"],
            response_model=RunListResponse,
            responses=error_responses(500),
        )
        router.add_api_route(
            "/renders/{run_id}/view",
            self.get_view,
            methods=["GET"],
            response_model=RunViewResponse,
            responses=error_responses(400, 404),
        )

    def list_runs(self) -> RunListResponse:
        """Return the terminal runs recorded on disk, newest first.

        ``ISystemAggregate`` is the single ``execute`` contract; list_runs is
        dispatched through execute(LIST_RUNS) so no suppression is needed.
        """
        response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LIST_RUNS)
        )
        items: list[ListRunsItemVO] = response.runs_list or []
        return RunListResponse(
            items=[
                ListRunsItemResponse(
                    run_id=item.run_id,
                    state=item.state,
                    input_path=item.input_path,
                    duration_s=item.duration_s,
                )
                for item in items
            ]
        )

    def get_view(self, run_id: str) -> dict[str, object]:
        """Return where the run is and what it produced so far."""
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
        snapshot = self._snapshot_for(identifier)
        if result is None and snapshot is None:
            raise run_not_found(run_id)
        return run_view_payload(identifier, snapshot, result)

    def _snapshot_for(self, run_id: Uuid) -> ProgressSnapshotVO | None:
        """Return the live snapshot for one run, or None once it is unknown.

        The controller answers ``KeyError`` for a run it never saw and
        ``RuntimeError`` for state it no longer holds; neither is a view
        failure, because terminal evidence may still exist for that run.
        """
        try:
            progress_response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_PROGRESS,
                    run_id=run_id,
                )
            )
            snapshot = progress_response.progress
        except (KeyError, RuntimeError):
            return None
        return None if snapshot is None or snapshot.run_id != run_id else snapshot


def run_view_payload(
    run_id: Uuid,
    snapshot: ProgressSnapshotVO | None,
    result: RunResultVO | None,
) -> dict[str, object]:
    """Serialize the five documented view fields from controller evidence.

    ``output_path`` stays null until the run finished with an artifact and
    ``error`` stays null until it stopped with one, so the dashboard can render
    the view without guessing which fields a running run is allowed to carry.
    """
    if result is not None:
        stage: str = result.state.value
    elif snapshot is not None:
        stage = snapshot.progress.stage.value
    else:
        raise run_not_found(str(run_id))
    return {
        "run_id": str(run_id),
        "stage": stage,
        "progress": _progress_percent(snapshot, result),
        "output_path": _output_path(result),
        "error": None
        if result is None or result.error is None
        else {
            "code": result.error.code.value,
            "message": result.error.message.value,
            "stage": result.error.stage.value,
        },
    }


def _progress_percent(
    snapshot: ProgressSnapshotVO | None, result: RunResultVO | None
) -> float:
    if snapshot is not None and (result is None or snapshot.run_id == result.run_id):
        return float(snapshot.percent)
    if result is not None:
        return 100.0 if result.completed else 0.0
    return 0.0


def _output_path(result: RunResultVO | None) -> str | None:
    if result is None or not result.completed or result.video_path is None:
        return None
    return result.video_path.value


__all__ = ["RunViewController", "run_view_payload"]
