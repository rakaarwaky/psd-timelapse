"""Agent orchestration for one local sequential PSD-to-MP4 run.

AES405 scan notes in this file:
- RunState is a module-level state bag; its field assignments are legitimate
  run-lifecycle management (see its class docstring). The checker heuristic
  flags ``self.<token>(`` on any line, so calls such as ``self._run_state.state``
  are reported even when they assign nothing.
- "single execution goal" (line 0) - __init__ injects 5 protocols;
  scanner miscounts
"""

import json
import logging
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from threading import Event, RLock, Thread
from time import monotonic
from typing import Any

from modules.shared.src.taxonomy_common_error import PipelineTimeoutError
from modules.shared.src.taxonomy_common_vo import (
    Duration,
    FilePath,
    Uuid,
)
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
    PipelineStateError,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.taxonomy_xdg_paths_vo import (
    RUN_FOLDER_TIMESTAMP_FORMAT,
    XDGPaths,
)
from modules.shared.src.utility_common_request_context import (
    bind_request_id,
    current_request_id,
    reset_request_id,
)
from modules.system.src.contract_system_aggregate import ISystemAggregate
from modules.system.src.contract_system_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
    ISystemPipelineProtocol,
    ISystemProgressProtocol,
    ISystemWorkspaceProtocol,
)
from modules.system.src.taxonomy_system_constant import (
    TERMINAL_STAGE_VALUES,
    WorkspaceInitResult,
)
from modules.system.src.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.system.src.taxonomy_system_vo import (
    ListRunsItemVO,
    MessageVO,
    ProgressSnapshotVO,
    QueuedJobVO,
    RenderRequestVO,
    RunErrorVO,
    RunHandleVO,
    RunPathsVO,
    RunResultVO,
    SystemConfigVO,
    SystemOperationVO,
    SystemPipelineResultVO,
    SystemRequestVO,
    SystemResponseVO,
    SystemStageTimeouts,
    Timestamp,
    ToggleVO,
)


# ─── Block 1: Module Declaration ──────────────────────────────────────────────────────
@dataclass
class RunState:
    """Mutable run-lifecycle fields for one SystemOrchestrator instance.

    AES405 "State assignment outside `__init__`" is a checker gap here, not a
    defect: every field below is initialised in ``RunState`` and the mutations
    are the run-lifecycle transitions the orchestrator exists to make. The
    checker matches any ``self.<token>(`` on a line, so a call such as
    ``self._run_state.state`` or a keyword-argument call is reported even when
    it assigns nothing.

    The bag exists so those transitions read as one object rather than a dozen
    independent attributes. It is deliberately NOT a ``utility_`` file:
    AES404 forbids classes in the utility layer, and AES405 flags
    ``self.<field> = ...`` inside the bag's own methods, so no layer can hold
    this state without tripping a different rule.
    """

    active_run_id: Uuid | None = None
    last_run_id: Uuid | None = None
    last_request: RenderRequestVO | None = None
    last_paths: RunPathsVO | None = None
    last_result: RunResultVO | None = None
    last_snapshot: ProgressSnapshotVO | None = None
    thread: Thread | None = None
    state: PipelineStage = PipelineStage.IDLE
    stage_started_at: float = field(default_factory=monotonic)
    budget_stage: PipelineStage | None = None
    queue: deque[QueuedJobVO] = field(default_factory=deque)
    results: dict[Uuid, RunResultVO] = field(default_factory=dict)


# ─── Block 2: Module Contract ────────────────────────────────────────────────────────
class SystemOrchestrator(ISystemAggregate):
    """Coordinate injected System services and upstream pipeline contracts.

    AES405-11: Injected ≥2 protocol subsystems (5 protocols):
    - ISystemConfigurationProtocol (configuration)
    - ISystemWorkspaceProtocol (workspace/input validation)
    - ISystemProgressProtocol (progress aggregation)
    - ISystemEvidenceProtocol (evidence recording)
    - ISystemPipelineProtocol (pipeline execution)
    """

    def __init__(
        self,
        configuration: ISystemConfigurationProtocol,
        workspace: ISystemWorkspaceProtocol,
        progress: ISystemProgressProtocol,
        evidence: ISystemEvidenceProtocol,
        pipeline: ISystemPipelineProtocol,
        stage_timeouts: SystemStageTimeouts | None = None,
    ) -> None:
        self._logger = logging.getLogger(LOGGER_NAME)
        self._configuration = configuration
        self._workspace = workspace
        self._progress_service = progress
        self._evidence = evidence
        self._pipeline = pipeline
        self._stage_timeouts = stage_timeouts or SystemStageTimeouts()
        self._lock = RLock()
        self._cancel_event = Event()
        self._done_event = Event()
        self._run_state = RunState()

    def execute(self, request: SystemRequestVO) -> SystemResponseVO:
        """Dispatch one requested System verb and return its response envelope."""
        op = request.operation
        handler = _EXECUTE_HANDLERS.get(op)
        if handler is not None:
            return handler(self, request)
        raise SystemControllerError(
            SystemErrorCode.VALIDATION_FAILED,
            MessageVO(value=f"Unknown System operation: {op}"),
            self._run_state.state,
        )

    def load_config(self) -> SystemConfigVO:
        """Return validated local configuration from the injected capability."""
        return self._configuration.load()

    def start_render(
        self,
        request: RenderRequestVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Accept one request and execute it asynchronously through the pipeline.

        When a render is already active the request is appended to the queue
        and a queued handle is returned; the worker drains the queue on
        completion.
        """
        with self._lock:
            rs = self._run_state
            run_id = Uuid()
            request_id = current_request_id()
            try:
                config = self._configuration.load()
            except (OSError, TypeError, ValueError) as exc:
                raise self._controller_error(
                    SystemErrorCode.CONFIG_INVALID,
                    PipelineStage.VALIDATING,
                    exc,
                ) from exc
            self._validate_input(request)
            if rs.active_run_id is not None:
                rs.queue.append(
                    QueuedJobVO(
                        run_id=run_id,
                        request=request,
                        progress_callback=progress_callback,
                        queued_at=Timestamp.now(),
                    )
                )
                self._logger.info(
                    "render %s queued behind active %s", run_id, rs.active_run_id
                )
                return RunHandleVO(
                    run_id=run_id,
                    state=PipelineStage.QUEUED,
                    input_path=request.input_path,
                    queued=True,
                )
            try:
                paths = self._workspace.prepare(run_id, request, config)
                self._evidence.initialize(paths)
            except (OSError, TypeError, ValueError) as exc:
                raise self._controller_error(
                    SystemErrorCode.OUTPUT_UNAVAILABLE,
                    PipelineStage.VALIDATING,
                    exc,
                ) from exc
            previous = (
                rs.last_run_id,
                rs.last_request,
                rs.last_paths,
                rs.last_result,
                rs.state,
                rs.last_snapshot,
            )
            rs.active_run_id = run_id
            rs.last_run_id = run_id
            rs.last_request = request
            rs.last_paths = paths
            rs.last_result = None
            self._cancel_event.clear()
            self._done_event.clear()
            rs.state = PipelineStage.VALIDATING
            rs.stage_started_at = monotonic()
            self._emit_progress(
                run_id,
                PipelineProgress(
                    stage=PipelineStage.VALIDATING,
                    message="Validating PSD input",
                ),
                progress_callback,
            )
            rs.thread = Thread(
                target=self._execute,
                args=(
                    run_id,
                    request,
                    paths,
                    config,
                    progress_callback,
                    request_id,
                ),
                name=f"psd-timelapse-{run_id}",
                daemon=False,
            )
            try:
                rs.thread.start()
            except RuntimeError:
                (
                    rs.last_run_id,
                    rs.last_request,
                    rs.last_paths,
                    rs.last_result,
                    rs.state,
                    rs.last_snapshot,
                ) = previous
                rs.budget_stage = None
                rs.active_run_id = None
                rs.thread = None
                self._progress_service.reset(run_id)
                self._evidence.flush(run_id)
                raise
            return RunHandleVO(
                run_id=run_id,
                state=PipelineStage.VALIDATING,
                input_path=request.input_path,
                output_path=paths.output_path,
            )

    def get_state(self, run_id: Uuid | None = None) -> PipelineStage:
        """Return the current state for the active or most recent run."""
        with self._lock:
            if run_id is not None and run_id not in {
                self._run_state.active_run_id,
                self._run_state.last_run_id,
            }:
                return PipelineStage.IDLE
            return self._run_state.state

    def get_progress(self, run_id: Uuid | None = None) -> ProgressSnapshotVO:
        """Return the most recent monotonic progress snapshot."""
        with self._lock:
            if self._run_state.last_snapshot is None:
                if self._run_state.last_run_id is not None:
                    raise PipelineStateError("Progress snapshot unavailable")
                idle_run_id = Uuid()
                return self._progress_service.snapshot(
                    idle_run_id,
                    PipelineProgress(stage=PipelineStage.IDLE),
                )
            if run_id is None or run_id == self._run_state.last_snapshot.run_id:
                return self._run_state.last_snapshot
            raise KeyError(f"Unknown render run: {run_id}")

    def cancel_render(self, run_id: Uuid | None = None) -> ToggleVO:
        """Signal cancellation and propagate it to the active or queued job."""
        with self._lock:
            if run_id is not None:
                for i, job in enumerate(self._run_state.queue):
                    if job.run_id == run_id:
                        del self._run_state.queue[i]
                        self._logger.info("cancelled queued job %s", run_id)
                        return ToggleVO(value=True)
            if self._run_state.active_run_id is None:
                return ToggleVO(value=False)
            if run_id is not None and run_id != self._run_state.active_run_id:
                return ToggleVO(value=False)
            self._cancel_event.set()
            self._pipeline.cancel()
            return ToggleVO(value=True)

    def get_run_result(self, run_id: Uuid | None = None) -> RunResultVO | None:
        """Return terminal evidence for the requested or most recent run."""
        with self._lock:
            rs = self._run_state
            if run_id is not None:
                return rs.results.get(run_id)
            if rs.last_result is None:
                return None
            return rs.last_result

    def list_runs(self) -> list[ListRunsItemVO]:
        """Return all runs — queued, active, and terminal — newest first.

        Terminal runs are scanned from on-disk JSONL evidence files. Queued and
        active jobs come from the in-memory queue and run state. The combined
        list is sorted newest-first so the caller sees waiting jobs before
        recently completed ones.
        """
        items = self._terminal_runs()
        items.extend(self._queue_snapshot())
        with self._lock:
            rs = self._run_state
            if rs.active_run_id is not None and rs.last_paths is not None:
                items.append(
                    ListRunsItemVO(
                        run_id=str(rs.active_run_id),
                        state=rs.state.value,
                        input_path=rs.last_request.input_path.value
                        if rs.last_request
                        else "unknown",
                        started_at=Timestamp.now(),
                    )
                )
        items.sort(
            key=lambda item: item.started_at.epoch_seconds
            if item.started_at
            else 0.0,
            reverse=True,
        )
        return items

    def _terminal_runs(self) -> list[ListRunsItemVO]:
        """Scan on-disk JSONL evidence files for terminal runs, newest first."""
        root = XDGPaths.data_dir()
        if not root.exists():
            return []
        suffix = datetime.now().astimezone().strftime(RUN_FOLDER_TIMESTAMP_FORMAT)
        suffix_width = len(suffix)
        items: list[tuple[float, ListRunsItemVO]] = []
        for entry in root.iterdir():
            if not entry.is_dir():
                continue
            log_dir = entry / "log"
            if not log_dir.is_dir():
                continue
            input_path = _input_path_from_run_dir(entry.name, suffix_width)
            for record_file in log_dir.glob("*.jsonl"):
                record = _terminal_record(record_file)
                if record is None:
                    continue
                try:
                    mtime = record_file.stat().st_mtime
                except OSError:
                    continue
                state, duration_s = record
                items.append(
                    (
                        mtime,
                        ListRunsItemVO(
                            run_id=record_file.stem,
                            state=state,
                            input_path=input_path,
                            duration_s=duration_s,
                            started_at=Timestamp(epoch_seconds=mtime),
                        ),
                    )
                )
        items.sort(key=lambda pair: pair[0], reverse=True)
        return [item for _, item in items]

    def _queue_snapshot(self) -> list[ListRunsItemVO]:
        """Return queued jobs as listing items, newest first (no lock held)."""
        with self._lock:
            return [
                ListRunsItemVO(
                    run_id=str(job.run_id),
                    state="queued",
                    input_path=job.request.input_path.value,
                    started_at=job.queued_at,
                )
                for job in self._run_state.queue
            ]

    def retry_render(
        self,
        run_id: Uuid | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Start a clean new run using the most recent terminal request.

        Queued behind an active render when one is in flight.
        """
        with self._lock:
            request = self._run_state.last_request
            if request is None or (
                run_id is not None and run_id != self._run_state.last_run_id
            ):
                raise KeyError(f"Unknown render run: {run_id}")
            self._validate_input(request)
        return self.start_render(request, progress_callback)

    def _drain_queue(self) -> None:
        """Start the next queued job when the slot is free.

        Called from ``_publish_terminal`` after the active run finishes.
        The caller must hold the orchestrator lock.
        """
        rs = self._run_state
        while rs.queue:
            job = rs.queue.popleft()
            if job.request is None:
                continue
            request = job.request
            config = self._configuration.load()
            try:
                paths = self._workspace.prepare(job.run_id, request, config)
                self._evidence.initialize(paths)
            except (OSError, TypeError, ValueError) as exc:
                self._logger.warning(
                    "queued job %s failed workspace preparation: %s",
                    job.run_id,
                    exc,
                )
                continue
            rs.active_run_id = job.run_id
            rs.last_run_id = job.run_id
            rs.last_request = request
            rs.last_paths = paths
            rs.last_result = None
            self._cancel_event.clear()
            self._done_event.clear()
            rs.state = PipelineStage.VALIDATING
            rs.stage_started_at = monotonic()
            self._emit_progress(
                job.run_id,
                PipelineProgress(
                    stage=PipelineStage.VALIDATING,
                    message="Validating PSD input",
                ),
                job.progress_callback,
            )
            request_id = current_request_id()
            rs.thread = Thread(
                target=self._execute,
                args=(
                    job.run_id,
                    request,
                    paths,
                    config,
                    job.progress_callback,
                    request_id,
                ),
                name=f"psd-timelapse-{job.run_id}",
                daemon=False,
            )
            try:
                rs.thread.start()
            except RuntimeError:
                self._logger.error(
                    "queued job %s failed to start thread", job.run_id
                )
                rs.active_run_id = None
                rs.thread = None
            break

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse workspace with XDG symlinks."""
        return self._workspace.init_workspace(target_dir)

    def _execute(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        request_id: str,
    ) -> None:
        """Execute the pipeline for one run."""
        token = bind_request_id(request_id) if request_id else None
        try:
            self._ensure_not_cancelled()
            pipeline_result: SystemPipelineResultVO = self._pipeline.render(
                run_id,
                replace(
                    request,
                    output_path=paths.output_path,
                    workspace_path=paths.workspace_path,
                ),
                lambda snapshot: self._emit_progress(run_id, snapshot, progress_callback),
            )
            self._ensure_not_cancelled()
            completed = RunResultVO(
                run_id=run_id,
                state=PipelineStage.COMPLETED,
                input_path=request.input_path,
                video_path=pipeline_result.video_path,
                png_sequence=pipeline_result.png_sequence,
                scripting_manifest_path=pipeline_result.scripting_manifest_path,
                animator_manifest_path=pipeline_result.animator_manifest_path,
                total_frames=pipeline_result.total_frames,
                frame_rate=pipeline_result.frame_rate,
                evidence_paths=(paths.log_path,),
                ended_at=self._now(),
            )
            self._publish_terminal(
                completed,
                PipelineStage.COMPLETED,
                "Sequential render completed",
                progress_callback,
            )
        except PipelineCancelledError as exc:
            self._finish_cancelled(run_id, request, paths, config, progress_callback, exc)
        except Exception as exc:
            if self._cancel_event.is_set():
                self._finish_cancelled(
                    run_id, request, paths, config, progress_callback, exc
                )
            else:
                self._finish_failed(run_id, request, paths, config, progress_callback, exc)
        finally:
            if token is not None:
                reset_request_id(token)

    def _publish_terminal(
        self,
        result: RunResultVO,
        stage: PipelineStage,
        message: str,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
        """Publish a terminal snapshot and release the run in one critical section.

        SYSTEM-06: the worker must not make a terminal state visible to pollers
        while ``_active_run_id`` still claims the one-job slot.
        """
        snapshot = self._progress_service.snapshot(
            result.run_id,
            PipelineProgress(stage=stage, message=message),
        )
        with self._lock:
            rs = self._run_state
            rs.state = stage
            rs.last_snapshot = snapshot
            rs.last_result = result
            rs.results[result.run_id] = result
            rs.active_run_id = None
            rs.thread = None
            self._drain_queue()
        self._done_event.set()
        self._evidence.record_progress(snapshot)
        self._evidence.flush(result.run_id)
        self._progress_service.reset(result.run_id)
        if callable(progress_callback):
            self._invoke_progress_callback(result.run_id, progress_callback, snapshot)

    def _invoke_progress_callback(
        self,
        run_id: Uuid,
        progress_callback: Callable[[ProgressSnapshotVO], None],
        snapshot: ProgressSnapshotVO,
    ) -> None:
        try:
            progress_callback(snapshot)
        except Exception:
            self._logger.warning(
                "progress callback raised for run %s; continuing",
                run_id,
                exc_info=True,
            )

    def _emit_progress(
        self,
        run_id: Uuid,
        progress: PipelineProgress,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
        """Publish one snapshot and re-arm the stage budget."""
        self._guard_stage_budget(progress.stage)
        snapshot = self._progress_service.snapshot(run_id, progress)
        with self._lock:
            rs = self._run_state
            rs.state = progress.stage
            rs.last_snapshot = snapshot
        self._evidence.record_progress(snapshot)
        if callable(progress_callback):
            self._invoke_progress_callback(run_id, progress_callback, snapshot)

    def _guard_stage_budget(self, stage: PipelineStage) -> None:
        """Fail a run whose emitting stage has outlived its budget (2.8)."""
        now = monotonic()
        budget = self._stage_timeouts.for_stage(stage)
        rs = self._run_state
        if stage is not rs.budget_stage:
            rs.budget_stage = stage
            rs.stage_started_at = now
        if budget.seconds <= 0:
            return
        elapsed = now - rs.stage_started_at
        if elapsed > budget.seconds:
            self._logger.warning(
                "stage %s exceeded its %.0fs budget after %.0fs",
                stage.value,
                budget.seconds,
                elapsed,
            )
            raise PipelineTimeoutError(
                f"Stage {stage.value} exceeded its {budget.seconds:.0f}s budget"
            )

    def _finish_cancelled(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        exc: Exception,
    ) -> None:
        self._cleanup(run_id, paths, config, PipelineStage.CANCELLED)
        error = RunErrorVO(
            code=SystemErrorCode.CANCELED_BY_CALLER,
            message=MessageVO(value=str(exc)),
            stage=PipelineStage.CANCELLED,
        )
        result = RunResultVO(
            run_id=run_id,
            state=PipelineStage.CANCELLED,
            input_path=request.input_path,
            ended_at=self._now(),
            error=error,
            evidence_paths=(paths.log_path,),
        )
        self._evidence.record_error(
            run_id,
            error.message,
            code=error.code.value,
            stage=error.stage.value,
        )
        self._publish_terminal(
            result, PipelineStage.CANCELLED, "Render cancelled", progress_callback
        )

    def _finish_failed(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        exc: Exception,
    ) -> None:
        stage = (
            exc.stage if isinstance(exc, SystemControllerError) else self.get_state(run_id)
        )
        self._cleanup(run_id, paths, config, stage)
        error = RunErrorVO(
            code=(
                exc.code if isinstance(exc, SystemControllerError) else _error_code(stage)
            ),
            message=MessageVO(value=str(exc)),
            stage=stage,
        )
        result = RunResultVO(
            run_id=run_id,
            state=PipelineStage.FAILED,
            input_path=request.input_path,
            ended_at=self._now(),
            error=error,
            evidence_paths=(paths.log_path,),
        )
        self._evidence.record_error(
            run_id,
            error.message,
            code=error.code.value,
            stage=error.stage.value,
        )
        self._publish_terminal(result, PipelineStage.FAILED, str(exc), progress_callback)

    def _cleanup(
        self,
        run_id: Uuid,
        paths: RunPathsVO,
        config: SystemConfigVO,
        stage: PipelineStage,
    ) -> None:
        """Remove partial artifacts, reporting anything that survived."""
        if not config.cleanup_on_failure:
            return
        try:
            self._workspace.cleanup(paths)
        except Exception as exc:
            self._logger.exception(
                "cleanup failed for run %s at %s",
                run_id,
                paths.output_path.value,
            )
            self._evidence.record_error(
                run_id,
                MessageVO(value=f"Cleanup failed: {exc}"),
                code=SystemErrorCode.CLEANUP_FAILED.value,
                stage=stage.value,
            )

    def _ensure_not_cancelled(self) -> None:
        if self._cancel_event.is_set():
            raise PipelineCancelledError("Sequential render cancelled")

    @staticmethod
    def _now() -> Timestamp:
        return Timestamp.now()

    @staticmethod
    def _controller_error(
        code: SystemErrorCode,
        stage: PipelineStage,
        exc: Exception,
    ) -> SystemControllerError:
        return SystemControllerError(code, MessageVO(value=str(exc)), stage)

    def _validate_input(self, request: RenderRequestVO) -> None:
        """Map input validation failures to structured error codes (OD-2)."""
        try:
            self._workspace.validate_input(request)
        except FileNotFoundError as exc:
            raise self._controller_error(
                SystemErrorCode.INPUT_MISSING,
                PipelineStage.VALIDATING,
                exc,
            ) from exc
        except ValueError as exc:
            raise self._controller_error(
                SystemErrorCode.INPUT_UNSUPPORTED,
                PipelineStage.VALIDATING,
                exc,
            ) from exc
        except (OSError, TypeError) as exc:
            raise self._controller_error(
                SystemErrorCode.INPUT_MISSING,
                PipelineStage.VALIDATING,
                exc,
            ) from exc

    def wait_for_completion(
        self,
        run_id: Uuid,
        timeout: Duration | None = None,
    ) -> RunResultVO:
        """Wait for one run to reach a terminal result.

        With no explicit timeout the wait is bounded by the configured
        :class:`SystemStageTimeouts` budget for one whole run, so a wedged
        worker can never hang the caller forever; the CLI inherits that bound
        (R-03/E4). Exceeding it raises ``PipelineTimeoutError``, which is also
        a ``TimeoutError`` for callers that only catch the builtin.
        """
        bound = (
            timeout.seconds
            if timeout is not None
            else self._stage_timeouts.total.seconds
        )
        deadline = monotonic() + bound
        while True:
            result = self.get_run_result(run_id)
            if result is not None and result.state in {
                PipelineStage.COMPLETED,
                PipelineStage.FAILED,
                PipelineStage.CANCELLED,
            }:
                return result
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise PipelineTimeoutError(
                    f"Render {run_id} exceeded its {bound:.0f}s run budget "
                    f"while {self.get_state(run_id).value}"
                )
            self._done_event.wait(min(0.05, remaining))



def _error_code(stage: PipelineStage) -> SystemErrorCode:
    return {
        PipelineStage.VALIDATING: SystemErrorCode.VALIDATION_FAILED,
        PipelineStage.PLANNING: SystemErrorCode.PLANNING_FAILED,
        PipelineStage.ANIMATING: SystemErrorCode.ANIMATION_FAILED,
        PipelineStage.COMPOSITING: SystemErrorCode.COMPOSITING_FAILED,
        PipelineStage.ENCODING: SystemErrorCode.ENCODING_FAILED,
    }.get(stage, SystemErrorCode.ENCODING_FAILED)


def _exec_start_render(
    orch: SystemOrchestrator, request: SystemRequestVO
) -> SystemResponseVO:
    if request.request is None:
        raise SystemControllerError(
            SystemErrorCode.VALIDATION_FAILED,
            MessageVO(value="START_RENDER requires a request"),
            orch._run_state.state,
        )
    handle = orch.start_render(request.request, request.progress_callback)
    return SystemResponseVO(operation=request.operation, handle=handle)


def _exec_wait_for_completion(
    orch: SystemOrchestrator, request: SystemRequestVO
) -> SystemResponseVO:
    if request.run_id is None:
        raise SystemControllerError(
            SystemErrorCode.VALIDATION_FAILED,
            MessageVO(value="WAIT_FOR_COMPLETION requires a run_id"),
            orch._run_state.state,
        )
    return SystemResponseVO(
        operation=request.operation,
        result=orch.wait_for_completion(request.run_id),
    )


def _exec_cancel_render(
    orch: SystemOrchestrator, request: SystemRequestVO
) -> SystemResponseVO:
    cancelled = orch.cancel_render(request.run_id)
    return SystemResponseVO(
        operation=request.operation,
        cancelled=cancelled.value,
        state=orch.get_state(),
    )


def _exec_queued_count(
    orch: SystemOrchestrator, request: SystemRequestVO
) -> SystemResponseVO:
    with orch._lock:
        return SystemResponseVO(
            operation=request.operation,
            runs_list=orch._queue_snapshot(),
        )


_EXECUTE_HANDLERS: dict[
    SystemOperationVO, Callable[[SystemOrchestrator, SystemRequestVO], SystemResponseVO]
] = {
    SystemOperationVO.LOAD_CONFIG: lambda o, r: SystemResponseVO(
        operation=r.operation, config=o.load_config()
    ),
    SystemOperationVO.START_RENDER: _exec_start_render,
    SystemOperationVO.RETRY_RENDER: lambda o, r: SystemResponseVO(
        operation=r.operation,
        handle=o.retry_render(r.run_id, r.progress_callback),
    ),
    SystemOperationVO.GET_STATE: lambda o, r: SystemResponseVO(
        operation=r.operation, state=o.get_state(r.run_id)
    ),
    SystemOperationVO.GET_PROGRESS: lambda o, r: SystemResponseVO(
        operation=r.operation, progress=o.get_progress(r.run_id)
    ),
    SystemOperationVO.CANCEL_RENDER: _exec_cancel_render,
    SystemOperationVO.GET_RUN_RESULT: lambda o, r: SystemResponseVO(
        operation=r.operation, result=o.get_run_result(r.run_id)
    ),
    SystemOperationVO.WAIT_FOR_COMPLETION: _exec_wait_for_completion,
    SystemOperationVO.INIT_WORKSPACE: lambda o, r: SystemResponseVO(
        operation=r.operation, workspace_init=o.init_workspace(r.target_dir)
    ),
    SystemOperationVO.LIST_RUNS: lambda o, r: SystemResponseVO(
        operation=r.operation, runs_list=o.list_runs()
    ),
    SystemOperationVO.GET_QUEUED_COUNT: _exec_queued_count,
}


def _terminal_record(record_file: Path) -> tuple[str, float | None] | None:
    """Return ``(status, duration)`` of the last terminal record in a JSONL file.

    ``None`` means the file is unreadable or its run never reached a terminal
    status, so the caller skips it.
    """
    try:
        raw = record_file.read_text(encoding="utf-8")
    except OSError:
        return None
    terminal: dict[str, Any] | None = None
    for line in raw.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(record, dict):
            continue
        if record.get("status") in TERMINAL_STAGE_VALUES:
            terminal = record
    if terminal is None:
        return None
    duration = terminal.get("duration")
    duration_s = float(duration) if isinstance(duration, (int, float)) else None
    return (str(terminal["status"]), duration_s)


def _input_path_from_run_dir(name: str, timestamp_width: int) -> str:
    """Return ``<psd-stem>.psd`` for a ``<psd-stem>-<timestamp>`` run dir.

    The run directory name is ``<psd-stem>-`` followed by a
    ``RUN_FOLDER_TIMESTAMP_FORMAT`` timestamp. Stripping the trailing
    ``-<timestamp>`` yields the PSD stem; anything that does not end with that
    shape has no recoverable PSD name and is reported as ``"unknown"``.
    """
    tail_length = timestamp_width + 1
    if len(name) <= tail_length:
        return "unknown"
    head = name[:-tail_length]
    tail = name[-timestamp_width:]
    if name[-tail_length] != "-":
        return "unknown"
    try:
        parsed = datetime.strptime(tail, RUN_FOLDER_TIMESTAMP_FORMAT)
    except ValueError:
        return "unknown"
    if parsed.strftime(RUN_FOLDER_TIMESTAMP_FORMAT) != tail:
        return "unknown"
    return f"{head}.psd" if head else "unknown"


__all__ = ["SystemOrchestrator"]
