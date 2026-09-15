"""Agent orchestration for one local sequential PSD-to-MP4 run."""

from collections.abc import Callable
from dataclasses import replace
from threading import Event, RLock, Thread
from time import monotonic

from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    Uuid,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
    PipelineStateError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemConfigurationProtocol,
    SystemEvidenceProtocol,
    SystemProgressProtocol,
    SystemWorkspaceProtocol,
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
    SystemPipelineResultVO,
    Timestamp,
    ToggleVO,
)


class SystemOrchestrator(SystemAggregate):
    """Coordinate injected System services and upstream pipeline contracts."""

    def __init__(
        self,
        configuration: SystemConfigurationProtocol,
        workspace: SystemWorkspaceProtocol,
        progress: SystemProgressProtocol,
        evidence: SystemEvidenceProtocol,
        pipeline: SystemPipelineProtocol,
    ) -> None:
        self._configuration = configuration
        self._workspace = workspace
        self._progress_service = progress
        self._evidence = evidence
        self._pipeline = pipeline
        self._lock = RLock()
        self._cancel_event = Event()
        self._active_run_id: Uuid | None = None
        self._last_run_id: Uuid | None = None
        self._last_request: RenderRequestVO | None = None
        self._last_paths: RunPathsVO | None = None
        self._last_result: RunResultVO | None = None
        self._last_snapshot: ProgressSnapshotVO | None = None
        self._thread: Thread | None = None
        self._done_event = Event()
        self._state = PipelineStage.IDLE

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
            if self._active_run_id is not None:
                raise SystemControllerError(
                    SystemErrorCode.ACTIVE_JOB_CONFLICT,
                    MessageVO(value="A render is already active"),
                    self._state,
                )
            run_id = Uuid()
            try:
                config = self._configuration.load()
            except (OSError, TypeError, ValueError) as exc:
                raise self._controller_error(
                    SystemErrorCode.CONFIG_INVALID,
                    PipelineStage.VALIDATING,
                    exc,
                ) from exc
            try:
                self._workspace.validate_input(request)
                paths = self._workspace.prepare(run_id, request, config)
                self._evidence.initialize(paths)
            except (OSError, TypeError, ValueError) as exc:
                raise self._controller_error(
                    SystemErrorCode.INPUT_MISSING,
                    PipelineStage.VALIDATING,
                    exc,
                ) from exc
            self._active_run_id = run_id
            self._last_run_id = run_id
            self._last_request = request
            self._last_paths = paths
            self._last_result = None
            self._cancel_event.clear()
            self._done_event.clear()
            self._state = PipelineStage.VALIDATING
            self._emit_progress(
                run_id,
                PipelineProgress(
                    stage=PipelineStage.VALIDATING,
                    message="Validating PSD input",
                ),
                progress_callback,
            )
            self._thread = Thread(
                target=self._execute,
                args=(run_id, request, paths, config, progress_callback),
                name=f"psd-timelapse-{run_id}",
                daemon=True,
            )
            try:
                self._thread.start()
            except RuntimeError:
                # Roll the reservation back so a spawn failure cannot wedge
                # the controller into a permanent ACTIVE_JOB_CONFLICT (E1).
                self._active_run_id = None
                self._last_result = None
                self._thread = None
                self._state = PipelineStage.IDLE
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
                self._active_run_id,
                self._last_run_id,
            }:
                return PipelineStage.IDLE
            return self._state

    def get_progress(self, run_id: Uuid | None = None) -> ProgressSnapshotVO:
        """Return the most recent monotonic progress snapshot."""
        with self._lock:
            if self._last_snapshot is None:
                if self._last_run_id is not None:
                    raise PipelineStateError("Progress snapshot unavailable")
                idle_run_id = Uuid()
                return self._progress_service.snapshot(
                    idle_run_id,
                    PipelineProgress(stage=PipelineStage.IDLE),
                )
            if run_id is None or run_id == self._last_snapshot.run_id:
                return self._last_snapshot
            raise KeyError(f"Unknown render run: {run_id}")

    def cancel_render(self, run_id: Uuid | None = None) -> ToggleVO:
        """Signal cancellation and propagate it to the active Compositor pipeline."""
        with self._lock:
            if self._active_run_id is None:
                return ToggleVO(value=False)
            if run_id is not None and run_id != self._active_run_id:
                return ToggleVO(value=False)
            self._cancel_event.set()
            self._pipeline.cancel()
            return ToggleVO(value=True)

    def get_run_result(self, run_id: Uuid | None = None) -> RunResultVO | None:
        """Return terminal evidence for the requested or most recent run."""
        with self._lock:
            if self._last_result is None:
                return None
            if run_id is not None and run_id != self._last_result.run_id:
                return None
            return self._last_result

    def retry_render(
        self,
        run_id: Uuid | None = None,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None = None,
    ) -> RunHandleVO:
        """Start a clean new run using the most recent terminal request."""
        with self._lock:
            if self._active_run_id is not None:
                raise SystemControllerError(
                    SystemErrorCode.ACTIVE_JOB_CONFLICT,
                    MessageVO(value="A render is already active"),
                    self._state,
                )
            request = self._last_request
            if request is None or (run_id is not None and run_id != self._last_run_id):
                raise KeyError(f"Unknown render run: {run_id}")
            # Re-validate before planning: the PSD may have been deleted or
            # replaced since the last run (BF-2, System FR-002).
            self._workspace.validate_input(request)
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

        Defaults to a 1-hour bound so a wedged worker can never hang the
        caller forever; the CLI inherits the bound (R-03/E4).
        """
        bound = timeout.seconds if timeout is not None else 3600.0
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
                raise TimeoutError(
                    f"Render did not finish within {bound:.0f}s: {run_id}"
                )
            self._done_event.wait(timeout=min(0.05, remaining))

    def _execute(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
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
            self._emit_stage(
                run_id,
                PipelineStage.COMPLETED,
                "Sequential render completed",
                progress_callback,
            )
            self._store_result(completed)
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

    def _emit_stage(
        self,
        run_id: Uuid,
        stage: PipelineStage,
        message: str,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
        self._emit_progress(
            run_id,
            PipelineProgress(stage=stage, message=message),
            progress_callback,
        )

    def _emit_progress(
        self,
        run_id: Uuid,
        progress: PipelineProgress,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
    ) -> None:
        """Record one progress snapshot and forward it to the caller.

        Threading invariant: exactly one worker thread calls this method for the
        lifetime of a run. The ``_lock`` protects the shared state mutation;
        the evidence write and the external callback are lock-free so they
        never block the pipeline thread.
        """
        snapshot = self._progress_service.snapshot(run_id, progress)
        with self._lock:
            self._state = progress.stage
            self._last_snapshot = snapshot
        self._evidence.record_progress(snapshot)
        if callable(progress_callback):
            progress_callback(snapshot)

    def _store_result(self, result: RunResultVO) -> None:
        with self._lock:
            self._last_result = result
            self._state = result.state
            self._active_run_id = None
            self._thread = None
        self._done_event.set()
        self._progress_service.reset(result.run_id)

    def _finish_cancelled(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        exc: Exception,
    ) -> None:
        self._cleanup(run_id, paths, config)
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
        self._emit_stage(
            run_id, PipelineStage.CANCELLED, "Render cancelled", progress_callback
        )
        self._store_result(result)

    def _finish_failed(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        paths: RunPathsVO,
        config: SystemConfigVO,
        progress_callback: Callable[[ProgressSnapshotVO], None] | None,
        exc: Exception,
    ) -> None:
        self._cleanup(run_id, paths, config)
        stage = self.get_state(run_id)
        error = RunErrorVO(
            code=_error_code(stage),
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
        self._emit_stage(run_id, PipelineStage.FAILED, str(exc), progress_callback)
        self._store_result(result)

    def _cleanup(
        self, run_id: Uuid, paths: RunPathsVO, config: SystemConfigVO
    ) -> None:
        if not config.cleanup_on_failure:
            return
        try:
            self._workspace.cleanup(paths)
        except OSError as exc:
            # Cleanup failure is secondary to the cancellation/result per
            # System FRD FR-006: log it as CLEANUP_FAILED, never hide the
            # primary outcome (BF-1/M5/D-8, SYSTEM-02 P0).
            self._evidence.record_error(
                run_id,
                MessageVO(value=f"Cleanup failed: {exc}"),
                code=SystemErrorCode.CLEANUP_FAILED.value,
                stage=PipelineStage.CANCELLED.value,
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


def _error_code(stage: PipelineStage) -> SystemErrorCode:
    return {
        PipelineStage.VALIDATING: SystemErrorCode.VALIDATION_FAILED,
        PipelineStage.PLANNING: SystemErrorCode.PLANNING_FAILED,
        PipelineStage.ANIMATING: SystemErrorCode.ANIMATION_FAILED,
        PipelineStage.COMPOSITING: SystemErrorCode.COMPOSITING_FAILED,
        PipelineStage.ENCODING: SystemErrorCode.ENCODING_FAILED,
    }.get(stage, SystemErrorCode.ENCODING_FAILED)


__all__ = ["SystemOrchestrator"]
