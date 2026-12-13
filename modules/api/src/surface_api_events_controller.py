"""Server-sent progress events for the local PSD Timelapse API surface.

``GET /api/renders/{run_id}/events`` opens one stream per run and carries the
three documented events — ``state``, ``progress``, ``terminal`` — from the
controller to the dashboard, then closes the stream at the terminal event. The
transport is server-sent events, not a socket: progress only travels server to
client here, and cancellation, render start, and config are already
``POST``/``GET`` routes (owner decision 2026-09-15, API-01).

The endpoint reuses the polled aggregate contract: it reads ``get_progress`` and
``get_run_result`` rather than reaching into worker internals, so the stream and
the ``/view`` route never disagree about where a run is.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from modules.api.src.surface_api_response_view import (
    invalid_run_id,
    parse_run_id,
    progress_payload,
    run_not_found,
    run_result_payload,
    state_payload,
)
from modules.api.src.surface_api_schema_view import error_responses
from modules.shared.src.taxonomy_common_vo import Uuid
from modules.shared.src.taxonomy_pipeline_state_vo import PipelineStage
from modules.system.src.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.system.src.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RunResultVO,
    SystemOperationVO,
    SystemRequestVO,
)

_TERMINAL_STAGES = frozenset(
    {PipelineStage.COMPLETED, PipelineStage.FAILED, PipelineStage.CANCELLED}
)
_POLL_SECONDS = 0.15
_RETRY_MS = int(_POLL_SECONDS * 1000)


class EventsController:
    """Stream one run's progress to the dashboard over server-sent events."""

    def __init__(self, orchestrator: ISystemAggregate) -> None:
        self._orchestrator = orchestrator

    def register(self, router: APIRouter) -> None:
        """Mount the events route on the API router."""
        router.add_api_route(
            "/renders/{run_id}/events",
            self.stream,
            methods=["GET"],
            responses={
                200: {
                    "description": "Server-sent progress events for one run.",
                    "content": {"text/event-stream": {}},
                },
                **error_responses(400, 404),
            },
        )

    def stream(self, run_id: str, request: Request) -> StreamingResponse:
        """Open one progress stream, or 404 before streaming for an unknown run."""
        identifier = parse_run_id(run_id)
        if identifier is None:
            raise invalid_run_id(run_id)
        if not self._is_known(identifier):
            raise run_not_found(run_id)
        return StreamingResponse(
            self._frames(identifier, request),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    def _is_known(self, run_id: Uuid) -> bool:
        """Return True when the controller still tracks this run or its evidence."""
        try:
            result_response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_RUN_RESULT,
                    run_id=run_id,
                )
            )
            if result_response.result is not None:
                return True
            progress_response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_PROGRESS,
                    run_id=run_id,
                )
            )
            if progress_response.progress is None:
                return False
            return progress_response.progress.run_id == run_id
        except (KeyError, RuntimeError):
            return False

    def _opening_state(
        self,
        run_id: Uuid,
        result: RunResultVO | None,
        snapshot: ProgressSnapshotVO | None,
    ) -> dict[str, object] | None:
        """Return the run's current state payload for the stream's first frame.

        A terminal result wins because a finished run has forgotten its
        progress snapshot; a run that vanished between the 404 guard and this
        read yields ``None`` and the stream simply carries no state frame.
        """
        if result is not None and result.state in _TERMINAL_STAGES:
            return state_payload(result.state, run_id, terminal=True)
        if snapshot is None:
            return None
        return state_payload(snapshot.progress.stage, run_id, terminal=False)

    def _snapshot(self, run_id: Uuid) -> tuple[RunResultVO | None, ProgressSnapshotVO | None]:
        """Return one run's result and progress snapshot, never raising.

        One read pair per poll instead of the three-query interleaving the
        stream used to perform inside the loop, so a terminal result and its
        snapshot can never disagree across two separate passes and a vanished
        run degrades to ``(None, None)`` rather than an exception.
        """
        try:
            result_response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_RUN_RESULT,
                    run_id=run_id,
                )
            )
            result = result_response.result
            progress_response = self._orchestrator.execute(
                SystemRequestVO(
                    operation=SystemOperationVO.GET_PROGRESS,
                    run_id=run_id,
                )
            )
            snapshot = progress_response.progress
        except (KeyError, RuntimeError):
            return None, None
        if snapshot is None or snapshot.run_id != run_id:
            return result, None
        return result, snapshot

    async def _frames(self, run_id: Uuid, request: Request) -> AsyncIterator[str]:
        """Yield SSE frames until the run reaches a terminal state."""
        yield f"retry: {_RETRY_MS}\n\n"
        # FRD § 3.1: the stream opens with the run's current ``state`` event.
        # A reconnecting client re-issues this GET, so the same opening frame
        # doubles as the post-reconnect state re-emit without replay.
        seq = 0
        result, snapshot = self._snapshot(run_id)
        opening = self._opening_state(run_id, result, snapshot)
        if opening is not None:
            yield _event("state", opening, seq)
            seq += 1
        last_progress: dict[str, object] | None = None
        while True:
            result, snapshot = self._snapshot(run_id)
            if result is not None and result.state in _TERMINAL_STAGES:
                yield _event("terminal", run_result_payload(result), seq)
                return
            if snapshot is not None:
                payload = progress_payload(snapshot)
                if payload != last_progress:
                    last_progress = payload
                    yield _event("progress", payload, seq)
                    seq += 1
            if await request.is_disconnected():
                return
            await asyncio.sleep(_POLL_SECONDS)


def _event(name: str, data: dict[str, object], event_id: int) -> str:
    """Serialize one server-sent event frame."""
    return f"id: {event_id}\nevent: {name}\ndata: {json.dumps(data)}\n\n"


__all__ = ["EventsController"]
