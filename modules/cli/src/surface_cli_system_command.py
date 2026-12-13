"""Thin CLI surface over the local System controller aggregate."""

import json
from collections.abc import Callable
from uuid import UUID

from modules.cli.src.taxonomy_cli_error import CliExecutionError
from modules.shared.src.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO
from modules.system.src.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.system.src.taxonomy_system_vo import (
    ProgressSnapshotVO,
    RenderRequestVO,
    RunResultVO,
    SystemOperationVO,
    SystemRequestVO,
)


class SystemCommand:
    """Delegate CLI lifecycle actions to the injected System seam protocol."""

    def __init__(self, orchestrator: ISystemAggregate) -> None:
        self._orchestrator = orchestrator

    def run_start(
        self,
        input_path: str,
        output_path: str | None = None,
        *,
        wait: bool = False,
        raster_backend: str | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
        png_sequence: bool = False,
        background: str | None = None,
    ) -> int:
        """Start one render, print the run ID, and optionally wait for progress.

        When a render is already active the new request is queued; the run ID
        is returned immediately and the job starts when the active one
        finishes. With ``wait=True`` the CLI polls progress in the terminal
        until the run reaches a terminal state.
        """
        request = RenderRequestVO(
            input_path=PsdFilePathVO(value=input_path),
            output_path=None if output_path is None else FilePath(value=output_path),
            png_sequence=png_sequence,
            raster_backend=raster_backend,
            background=background,
        )

        last_line_len: list[int] = [0]

        def _progress(snapshot: ProgressSnapshotVO) -> None:
            if progress_callback is not None:
                progress_callback(snapshot)
                return
            line = (
                f"\r  [{snapshot.progress.stage.value:>11}] "
                f"{snapshot.percent:5.1f}%  {snapshot.message.value}"
            )
            pad = max(0, last_line_len[0] - len(line))
            print(f"{line}{' ' * pad}", end="", flush=True)
            last_line_len[0] = len(line)

        response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.START_RENDER,
                request=request,
                progress_callback=_progress,
            )
        )
        if response.handle is None:
            raise CliExecutionError("no active render to start")
        handle = response.handle
        print(f"Job ID: {handle.run_id}")
        if handle.output_path is not None:
            print(f"Output: {handle.output_path.value}")
        if handle.queued:
            print("Queued: waiting for active job to finish.")
        if wait:
            if progress_callback is None:
                print()
            result = self._orchestrator.wait_for_completion(handle.run_id)
            self._print_result(result)
            return 0 if result.completed else 1
        return 0

    def run_render(
        self,
        input_path: str,
        output_path: str | None = None,
        *,
        raster_backend: str | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
        png_sequence: bool = False,
        background: str | None = None,
    ) -> int:
        """Start one render, wait for completion, and print terminal evidence.

        With no ``progress_callback`` the classic CLI drives a single ``\\r``
        status line itself. A caller that owns its own progress
        rendering — the interactive studio's ``rich`` bar — passes a callback and
        the inline line is skipped, so the two never fight over the cursor.
        """
        return self.run_start(
            input_path,
            output_path,
            wait=True,
            raster_backend=raster_backend,
            progress_callback=progress_callback,
            png_sequence=png_sequence,
            background=background,
        )

    def run_job_list(self) -> int:
        """List all active, queued, and terminal jobs, oldest first."""
        response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LIST_RUNS)
        )
        items = response.runs_list or []
        rows = [
            {
                "id": item.run_id,
                "state": item.state,
                "input": item.input_path,
                "started_at": (
                    item.started_at.value.isoformat() if item.started_at else ""
                ),
            }
            for item in items
        ]
        print(json.dumps(rows, indent=2))
        return 0

    def run_status(self, run_id: str | None = None) -> int:
        """Print the current controller state and progress for one run."""
        state_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_STATE,
                run_id=None if run_id is None else Uuid(value=UUID(run_id)),
            )
        )
        state = state_response.state
        progress_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_PROGRESS,
                run_id=None if run_id is None else Uuid(value=UUID(run_id)),
            )
        )
        progress = progress_response.progress
        if progress is None:
            raise CliExecutionError("no active render to show")
        print(
            json.dumps(
                {
                    "run_id": str(progress.run_id),
                    "state": state.value,
                    "percent": progress.percent,
                    "stage": progress.progress.stage.value,
                    "message": progress.message.value,
                },
                indent=2,
            )
        )
        return 0

    def run_cancel(self, run_id: str | None = None) -> int:
        """Request cancellation of the active run."""
        cancel_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.CANCEL_RENDER,
                run_id=None if run_id is None else Uuid(value=UUID(run_id)),
            )
        )
        cancelled = cancel_response.cancelled
        if not cancelled:
            raise CliExecutionError("no active render to cancel")
        print(json.dumps({"cancelled": cancelled}))
        return 0

    def run_init(self, target_dir: str | None = None) -> int:
        """Initialize local .psdtimelapse workspace with XDG symlinks."""
        result = self._orchestrator.init_workspace(
            None if target_dir is None else FilePath(value=target_dir)
        )
        print(json.dumps(result, indent=2))
        return 0

    @staticmethod
    def _print_result(result: RunResultVO) -> None:
        """Print a result VO as JSON without embedding controller logic."""
        data = {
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
        print(json.dumps(data, indent=2))
