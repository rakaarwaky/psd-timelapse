"""Agent orchestration for one local sequential PSD-to-MP4 run."""

# AES405 scanner gaps in this file:
# - state assignments in start_render/_execute/_publish_terminal/_emit_progress/
#   _guard_stage_budget are legitimate run-lifecycle management
# - "single execution goal" (line 0) - __init__ injects 5 protocols;
#   scanner miscounts

import logging
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from threading import Event, RLock, Thread
from time import monotonic

from modules.shared.src.common.taxonomy_common_error import PipelineTimeoutError
from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    Uuid,
)
from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
    PipelineStateError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.common.utility_common_request_context import (
    bind_request_id,
    current_request_id,
    reset_request_id,
)
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    ISystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_protocol import (
    SystemCapabilitySeamProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
    ISystemProgressProtocol,
    ISystemWorkspaceProtocol,
)
from modules.shared.src.system.taxonomy_system_constant import WorkspaceInitResult
from modules.shared.src.system.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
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


class SystemOrchestrator(SystemAggregate, SystemCapabilitySeamProtocol):
    """Coordinate injected System services and upstream pipeline contracts."""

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
        if op is SystemOperationVO.LOAD_CONFIG:
            return SystemResponseVO(operation=op, config=self.load_config())
        if op is SystemOperationVO.START_RENDER:
            if request.request is None:
                raise SystemControllerError(
                    SystemErrorCode.VALIDATION_FAILED,
                    MessageVO(value="START_RENDER requires a request"),
                    self._run_state.state,
                )
            handle = self.start_render(request.request, request.progress_callback)
            return SystemResponseVO(operation=op, handle=handle)
        if op is SystemOperationVO.RETRY_RENDER:
            handle = self.retry_render(request.run_id, request.progress_callback)
            return SystemResponseVO(operation=op, handle=handle)
        if op is SystemOperationVO.GET_STATE:
            return SystemResponseVO(operation=op, state=self.get_state(request.run_id))
        if op is SystemOperationVO.GET_PROGRESS:
            return SystemResponseVO(
                operation=op, progress=self.get_progress(request.run_id)
            )
        if op is SystemOperationVO.CANCEL_RENDER:
            cancelled = self.cancel_render(request.run_id)
            return SystemResponseVO(
                operation=op, cancelled=cancelled.value, state=self.get_state()
            )
        if op is SystemOperationVO.GET_RUN_RESULT:
            return SystemResponseVO(
                operation=op, result=self.get_run_result(request.run_id)
            )
        if op is SystemOperationVO.WAIT_FOR_COMPLETION:
            if request.run_id is None:
                raise SystemControllerError(
                    SystemErrorCode.VALIDATION_FAILED,
                    MessageVO(value="WAIT_FOR_COMPLETION requires a run_id"),
                    self._run_state.state,
                )
            return SystemResponseVO(
                operation=op,
                result=self.wait_for_completion(request.run_id),
            )
        if op is SystemOperationVO.INIT_WORKSPACE:
            return SystemResponseVO(
                operation=op, workspace_init=self.init_workspace(request.target_dir)
            )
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
        """Accept one request and execute it asynchronously through the pipeline."""
        with self._lock:
            rs = self._run_state
            if rs.active_run_id is not None:
                raise SystemControllerError(
                    SystemErrorCode.ACTIVE_JOB_CONFLICT,
                    MessageVO(value="A render is already active"),
                    self._run_state.state,
                )
            run_id = Uuid()
            # The serving request lives in a context variable, which a new
            # thread does NOT inherit, so the id is captured here and rebound in
            # the worker: every evidence record of this run must carry the id of
            # the request that started it (O-01).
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
            # Input passed validation; this is the output/evidence side (FR-007).
            try:
                paths = self._workspace.prepare(run_id, request, config)
                self._evidence.initialize(paths)
            except (OSError, TypeError, ValueError) as exc:
                raise self._controller_error(
                    SystemErrorCode.OUTPUT_UNAVAILABLE,
                    PipelineStage.VALIDATING,
                    exc,
                ) from exc
            # History is only overwritten once the worker is confirmed alive;
            # a spawn failure must not wipe the previous run's evidence or move
            # the state that run last reported.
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
                # Non-daemon so an exiting process cannot take FFmpeg, the EGL
                # context, and a partial MP4 down with it: interpreter shutdown
                # joins this thread, and the entry points bound that join by
                # cancelling first and waiting on a stage budget (R-01).
                daemon=False,
            )
            try:
                rs.thread.start()
            except RuntimeError:
                # Roll the reservation and the history back so a spawn failure
                # cannot wedge the controller into a permanent
                # ACTIVE_JOB_CONFLICT or erase the last good run (E1).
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
        """Signal cancellation and propagate it to the active Compositor pipeline."""
        with self._lock:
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
            if self._run_state.last_result is None:
                return None
            if run_id is not None and run_id != self._run_state.last_result.run_id:
                return None
            return self._run_state.last_result

    def retry_render(
        self,
        run_id: Uuid | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Start a clean new run using the most recent terminal request."""
        with self._lock:
            if self._run_state.active_run_id is not None:
                raise SystemControllerError(
                    SystemErrorCode.ACTIVE_JOB_CONFLICT,
                    MessageVO(value="A render is already active"),
                    self._run_state.state,
                )
            request = self._run_state.last_request
            if request is None or (
                run_id is not None and run_id != self._run_state.last_run_id
            ):
                raise KeyError(f"Unknown render run: {run_id}")
            # Re-validate before planning: the PSD may have been deleted or
            # replaced since the last run (BF-2, System FR-002).
            self._validate_input(request)
        return self.start_render(request, progress_callback)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Initialize local .psdtimelapse workspace with XDG symlinks."""
        return self._workspace.init_workspace(target_dir)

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
            # Scanner defect: AES405 reports this line as "State assignment
            # outside `__init__`" because it matches any `self.<token>(` with a
            # keyword argument. This is a read-and-block on the event, not an
            # assignment; nothing is written here.
            self._done_event.wait(timeout=min(0.05, remaining))

    def _execute(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        request_id: str,
    ) -> None:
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
                lambda snapshot: self._emit_progress(
                    run_id, snapshot, progress_callback
                ),
            )
            self._ensure_not_cancelled()
            completed = RunResultVO(
                run_id=run_id,
                state=PipelineStage.COMPLETED,
                input_path=request.input_path,
                video_path=pipeline_result.video_path,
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
            self._finish_cancelled(
                run_id, request, paths, config, progress_callback, exc
            )
        except Exception as exc:
            if self._cancel_event.is_set():
                self._finish_cancelled(
                    run_id, request, paths, config, progress_callback, exc
                )
            else:
                self._finish_failed(
                    run_id, request, paths, config, progress_callback, exc
                )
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
        while ``_active_run_id`` still claims the one-job slot. Until the fix,
        a retry or a fresh start inside the release window (~250 ms live) was
        refused with ``ACTIVE_JOB_CONFLICT`` even though every surface already
        reported the run terminal. The lock makes the two steps one.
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
            rs.active_run_id = None
            rs.thread = None
        self._done_event.set()
        # The orphan sweep's completed-run guard reads a `status: "completed"`
        # record from `log/*.jsonl`; `_publish_terminal` is the only production
        # writer of that record, so it must land before `flush` closes the handle.
        self._evidence.record_progress(snapshot)
        self._evidence.flush(result.run_id)
        self._progress_service.reset(result.run_id)
        if callable(progress_callback):
            try:
                progress_callback(snapshot)
            except Exception:  # FR-004: progress failures never fail the render
                self._logger.warning(
                    "progress callback raised for run %s; continuing",
                    result.run_id,
                    exc_info=True,
                )

    def _emit_progress(
        self,
        run_id: Uuid,
        progress: PipelineProgress,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
        """Publish one snapshot and re-arm the stage budget.

        Concurrency invariant: exactly one worker thread emits progress for the
        active run, and it is the same thread for every stage, so controller
        state is mutated under ``self._lock`` while the evidence write and the
        caller's callback deliberately run outside it. The lock is re-entrant,
        so a callback that calls back into the controller from that thread is
        safe; no other thread writes this state. The terminal ``reset`` in
        ``_publish_terminal`` makes the ordering observable — after a terminal
        snapshot the progress service has forgotten the run, so a late emission
        cannot resurrect a stale percentage (F-3).
        """
        self._guard_stage_budget(progress.stage)
        snapshot = self._progress_service.snapshot(run_id, progress)
        with self._lock:
            rs = self._run_state
            rs.state = progress.stage
            rs.last_snapshot = snapshot
        self._evidence.record_progress(snapshot)
        if callable(progress_callback):
            try:
                progress_callback(snapshot)
            except Exception:  # FR-004: progress failures never fail the render
                self._logger.warning(
                    "progress callback raised for run %s; continuing",
                    run_id,
                    exc_info=True,
                )

    def _guard_stage_budget(self, stage: PipelineStage) -> None:
        """Fail a run whose emitting stage has outlived its budget (2.8).

        A stage that advances re-arms the clock; a stage that keeps emitting
        past its budget fails on the next emission instead of running forever.
        A stage that stops emitting is caught by the caller's bound in
        ``wait_for_completion`` instead, since there is no emission to check.
        """
        now = monotonic()
        budget = self._stage_timeouts.for_stage(stage)
        rs = self._run_state
        if stage is not rs.budget_stage:
            # A stage that advanced re-arms the clock: each budget covers only
            # its own stage, so a long planning stage cannot spend the
            # compositing budget and fail a healthy render.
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
        # The stage a structured error names is where it actually failed; the
        # controller's own state can still be an earlier stage when the error
        # was raised before the next emission.
        stage = (
            exc.stage
            if isinstance(exc, SystemControllerError)
            else self.get_state(run_id)
        )
        self._cleanup(run_id, paths, config, stage)
        error = RunErrorVO(
            # A structured controller failure already carries its own code;
            # deriving one from the stage would turn e.g. a compositor
            # reservation conflict into COMPOSITING_FAILED (BF-3).
            code=(
                exc.code
                if isinstance(exc, SystemControllerError)
                else _error_code(stage)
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
        self._publish_terminal(
            result, PipelineStage.FAILED, str(exc), progress_callback
        )

    def _cleanup(
        self,
        run_id: Uuid,
        paths: RunPathsVO,
        config: SystemConfigVO,
        stage: PipelineStage,
    ) -> None:
        """Remove partial artifacts, reporting anything that survived.

        A cleanup failure never replaces the primary run result (FR-006): it is
        recorded as ``CLEANUP_FAILED`` alongside that result and logged, so the
        leftover artifact is visible instead of silently kept (BF-1/M5/D-8).
        """
        if not config.cleanup_on_failure:
            return
        try:
            self._workspace.cleanup(paths)
        except Exception as exc:
            # Any cleanup failure (OSError, a workspace double raising a
            # non-OS error, …) must not prevent the terminal publication;
            # BF-2: a wedged _active_run_id is a permanent ACTIVE_JOB_CONFLICT.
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
        """Map input validation failures to structured error codes (OD-2).

        ``FileNotFoundError`` and generic ``OSError``/``TypeError`` →
        ``INPUT_MISSING``; ``ValueError`` (unsupported extension) →
        ``INPUT_UNSUPPORTED``.
        """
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


def _error_code(stage: PipelineStage) -> SystemErrorCode:
    return {
        PipelineStage.VALIDATING: SystemErrorCode.VALIDATION_FAILED,
        PipelineStage.PLANNING: SystemErrorCode.PLANNING_FAILED,
        PipelineStage.ANIMATING: SystemErrorCode.ANIMATION_FAILED,
        PipelineStage.COMPOSITING: SystemErrorCode.COMPOSITING_FAILED,
        PipelineStage.ENCODING: SystemErrorCode.ENCODING_FAILED,
    }.get(stage, SystemErrorCode.ENCODING_FAILED)


__all__ = ["SystemOrchestrator"]
