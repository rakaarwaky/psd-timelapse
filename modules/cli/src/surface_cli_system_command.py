"""Thin CLI surface over the local System controller aggregate."""

import json
from collections.abc import Callable
from uuid import UUID

from modules.shared.src.cli.taxonomy_cli_error import CliExecutionError
from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_vo import (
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

    def run_render(
        self,
        input_path: str,
        output_path: str | None = None,
        *,
        quiet: bool = False,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> int:
        """Start one render, wait for completion, and print terminal evidence.

        With no ``progress_callback`` the classic CLI drives a single ``\\r``
        status line itself (unless ``quiet``). A caller that owns its own progress
        rendering — the interactive studio's ``rich`` bar — passes a callback and
        the inline line is skipped, so the two never fight over the cursor.
        """
        request = RenderRequestVO(
            input_path=PsdFilePathVO(value=input_path),
            output_path=None if output_path is None else FilePath(value=output_path),
        )

        last_line_len: list[int] = [0]
        owns_progress = progress_callback is None

        def _progress(snapshot: ProgressSnapshotVO) -> None:
            if quiet:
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
                progress_callback=_progress if owns_progress else progress_callback,
            )
        )
        if response.handle is None:
            raise CliExecutionError("no active render to start")
        handle = response.handle
        result = self._orchestrator.wait_for_completion(handle.run_id)
        if owns_progress and not quiet:
            print()
        self._print_result(result)
        return 0 if result.completed else 1

    def run_status(self) -> int:
        """Print the current controller state and progress."""
        state_response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.GET_STATE)
        )
        state = state_response.state
        progress_response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.GET_PROGRESS)
        )
        progress = progress_response.progress
        if progress is None:
            raise CliExecutionError("no active render to show")
        print(
            json.dumps(
                {
                    "state": state.value,
                    "percent": progress.percent,
                    "stage": progress.progress.stage.value,
                    "message": progress.message.value,
                },
                indent=2,
            )
        )
        return 0

    def run_progress(self, run_id: str | None = None) -> int:
        """Print one run's current progress snapshot."""
        progress_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_PROGRESS,
                run_id=None if run_id is None else _uuid(run_id),
            )
        )
        progress = progress_response.progress
        if progress is None:
            raise CliExecutionError("no active render to show")
        print(
            json.dumps(
                {
                    "run_id": str(progress.run_id),
                    "stage": progress.progress.stage.value,
                    "current": progress.progress.current,
                    "total": progress.progress.total,
                    "percent": progress.percent,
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
                run_id=None if run_id is None else _uuid(run_id),
            )
        )
        cancelled = cancel_response.cancelled
        if not cancelled:
            raise CliExecutionError("no active render to cancel")
        print(json.dumps({"cancelled": cancelled}))
        return 0

    def run_result(self, run_id: str | None = None) -> int:
        """Print terminal run evidence, if available."""
        result_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.GET_RUN_RESULT,
                run_id=None if run_id is None else _uuid(run_id),
            )
        )
        result = result_response.result
        if result is None:
            raise CliExecutionError("no terminal run result available")
        self._print_result(result)
        return 0 if result.completed else 1

    def run_retry(self, run_id: str | None = None) -> int:
        """Retry the most recent terminal run and print its result."""
        retry_response = self._orchestrator.execute(
            SystemRequestVO(
                operation=SystemOperationVO.RETRY_RENDER,
                run_id=None if run_id is None else _uuid(run_id),
            )
        )
        if retry_response.handle is None:
            raise CliExecutionError("no terminal run to retry")
        handle = retry_response.handle
        result = self._orchestrator.wait_for_completion(handle.run_id)
        self._print_result(result)
        return 0 if result.completed else 1

    def run_config(self) -> int:
        """Print validated local System configuration."""
        config_response = self._orchestrator.execute(
            SystemRequestVO(operation=SystemOperationVO.LOAD_CONFIG)
        )
        if config_response.config is None:
            raise CliExecutionError("no active render to show")
        config = config_response.config
        print(
            json.dumps(
                {
                    "width": config.output_size.width,
                    "height": config.output_size.height,
                    "fps": config.frame_rate.fps,
                    "codec": config.codec.value,
                    "crf": config.crf.value,
                    "preset": config.preset.value,
                    "pixel_format": config.pixel_format.value,
                    "output_dir": config.output_dir.value,
                    "workspace_dir": config.workspace_dir.value,
                },
                indent=2,
            )
        )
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


def _uuid(value: str) -> Uuid:

    return Uuid(value=UUID(value))
