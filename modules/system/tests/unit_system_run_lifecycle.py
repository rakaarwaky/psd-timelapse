"""Lifecycle coverage for one System run: spawn, budget, evidence, cleanup.

Each test here pins a promise about the *shape* of a run rather than its output:
a refused thread spawn leaves the controller usable, a wedged stage becomes a
reported failure inside its own budget, evidence cannot decide the outcome of a
render, and a cleanup failure is recorded next to the real result instead of
replacing it.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import replace
from pathlib import Path
from threading import Event, Thread
from time import monotonic, sleep

import pytest

from modules.shared.src.common.contract_logging_protocol import IAppLoggerProtocol
from modules.shared.src.common.taxonomy_common_error import PipelineTimeoutError
from modules.shared.src.common.taxonomy_common_vo import (
    Duration,
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.common.utility_common_request_context import (
    bind_request_id,
    reset_request_id,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.compositor.contract_compositor_protocol import (
    CompositorCapabilitySeamProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    RunReservationError,
)
from modules.shared.src.renderer.contract_renderer_aggregate import RendererAggregate
from modules.shared.src.renderer.contract_renderer_protocol import (
    RendererCapabilitySeamProtocol,
)
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    ISystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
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
    RunPathsVO,
    RunResultVO,
    SystemConfigVO,
    SystemPipelineResultVO,
    SystemStageTimeouts,
    ToggleVO,
)
from modules.system.src import agent_system_orchestrator as orchestrator_module
from modules.system.src.agent_system_orchestrator import SystemOrchestrator
from modules.system.src.capabilities_system_evidence import (
    CapabilitiesSystemEvidence,
)
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline
from modules.system.src.capabilities_system_progress import CapabilitiesSystemProgress

_TERMINAL_STAGES = {
    PipelineStage.COMPLETED,
    PipelineStage.FAILED,
    PipelineStage.CANCELLED,
}


# ─── Doubles: shaped for lifecycle promises, unlike the controller suite ──
class CollectedAppLog(IAppLoggerProtocol):
    """Hold the logging port's records instead of opening the real app log.

    The evidence capability receives its logger from the root (X-A1), so a
    lifecycle test names what was reported without touching the XDG state dir.
    """

    def __init__(self) -> None:
        self.records: list[tuple[str, str]] = []

    def _record(self, level: str, message: str, *args: object) -> None:
        self.records.append((level, message % args if args else message))

    def debug(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        self._record("DEBUG", message, *args)

    def info(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        self._record("INFO", message, *args)

    def warning(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        self._record("WARNING", message, *args)

    def error(
        self,
        message: str,
        *args: object,
        exc_info: bool = False,
    ) -> None:
        self._record("ERROR", message, *args)


class ServingConfig(ISystemConfigurationProtocol):
    """Serve one configuration so a test can swap a single field."""

    def __init__(self, config: SystemConfigVO | None = None) -> None:
        self.config = config if config is not None else SystemConfigVO()

    def load(self) -> SystemConfigVO:
        return self.config


class ScratchWorkspace(ISystemWorkspaceProtocol):
    """Hand out real temp paths and count every request the controller made."""

    def __init__(self, scratch: Path) -> None:
        self._scratch = scratch
        self.validations = 0
        self.preparations = 0
        self.cleanups = 0
        self.cleanup_error: OSError | None = None

    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        del request
        self.validations += 1
        return ToggleVO(value=True)

    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        del request, config
        self.preparations += 1
        run_dir = self._scratch / str(run_id)
        run_dir.mkdir(parents=True, exist_ok=True)
        return RunPathsVO(
            run_id=run_id,
            output_path=FilePath(value=str(run_dir / "out.mp4")),
            workspace_path=FilePath(value=str(run_dir)),
            log_path=FilePath(value=str(run_dir / "evidence.jsonl")),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        del paths, preserve_debug
        self.cleanups += 1
        if self.cleanup_error is not None:
            raise self.cleanup_error
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        del target_dir
        return {"workspace": str(self._scratch)}


class CollectingEvidence(ISystemEvidenceProtocol):
    """Keep every lifecycle record the controller emitted, in order."""

    def __init__(self) -> None:
        self.initialized: list[Uuid] = []
        self.progress: list[ProgressSnapshotVO] = []
        self.codes: list[str] = []
        self.stages: list[str] = []
        self.messages: list[str] = []
        self.flushes: list[Uuid] = []

    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        self.initialized.append(paths.run_id)
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        self.progress.append(snapshot)
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        *,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        del run_id
        self.messages.append(message.value)
        self.codes.append(code)
        self.stages.append(stage)
        return ToggleVO(value=True)

    def flush(self, run_id: Uuid) -> ToggleVO:
        self.flushes.append(run_id)
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        return FilePath(value=f"/evidence/{run_id}.jsonl")


class StagedPipeline(ISystemPipelineProtocol):
    """Walk a scripted list of stage names, honouring a cancellation request.

    ``hold`` waits inside the current stage without emitting, ``loop`` emits the
    compositing stage until cancelled, and ``raise`` aborts the run. ``cancel``
    arms the stop flag only: the terminal CANCELLED stage is never published
    by the request itself but by the worker's unwind, so a double can stand in
    for the real pipeline's arm-then-unwind ordering (SYSTEM-06) without the
    double racing against its own unwind.
    """

    def __init__(self, script: tuple[str, ...], hold_seconds: float = 0.2) -> None:
        self._script = script
        self._hold = hold_seconds
        self._stop = Event()
        self._entered = Event()
        self.runs = 0

    @property
    def active(self) -> bool:
        """Report the protocol's liveness: started and not yet cancelled."""
        return self._entered.is_set() and not self._stop.is_set()

    @property
    def entered(self) -> bool:
        """Block until the worker has started the script."""
        return self._entered.wait(timeout=10.0)

    def render(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> SystemPipelineResultVO:
        del run_id, request
        self.runs += 1
        self._entered.set()
        for entry in self._script:
            if self._stop.is_set():
                raise PipelineCancelledError("staged pipeline cancelled")
            self._run_step(entry, progress_callback)
        if self._stop.is_set():
            raise PipelineCancelledError("staged pipeline cancelled")
        return SystemPipelineResultVO(
            video_path=FilePath(value="/scratch/out.mp4"),
            scripting_manifest_path=FilePath(value="/scratch/scripting.json"),
            animator_manifest_path=FilePath(value="/scratch/animator.json"),
            total_frames=FrameCount(value=1),
            frame_rate=FrameRate(fps=30.0),
        )

    def cancel(self) -> ToggleVO:
        self._stop.set()
        return ToggleVO(value=True)

    def _run_step(
        self,
        entry: str,
        progress_callback: Callable[[PipelineProgress], None],
    ) -> None:
        if entry == "hold":
            self._wait_until_stopped()
            return
        if entry == "raise":
            raise RuntimeError("staged pipeline failure")
        if entry == "loop":
            while not self._stop.is_set():
                progress_callback(PipelineProgress(stage=PipelineStage.COMPOSITING))
                sleep(0.005)
            raise PipelineCancelledError("staged pipeline cancelled")
        progress_callback(PipelineProgress(stage=PipelineStage(entry)))

    def _wait_until_stopped(self) -> None:
        deadline = monotonic() + self._hold
        while not self._stop.is_set() and monotonic() < deadline:
            sleep(0.005)


class ConflictedPipeline(ISystemPipelineProtocol):
    """Fail a run with a structured controller error mid-compositing."""

    def __init__(self, code: SystemErrorCode = SystemErrorCode.ACTIVE_JOB_CONFLICT):
        self._code = code

    @property
    def active(self) -> bool:
        """A run that always fails is never mid-flight."""
        return False

    def render(self, run_id, request, progress_callback) -> SystemPipelineResultVO:
        del run_id, request, progress_callback
        raise SystemControllerError(
            self._code,
            MessageVO(value="another compositor run holds the reservation"),
            PipelineStage.COMPOSITING,
        )

    def cancel(self) -> ToggleVO:
        return ToggleVO(value=True)


def _request() -> RenderRequestVO:
    return RenderRequestVO(input_path=PsdFilePathVO(value="fixture.psd"))


def _paths(scratch: Path) -> RunPathsVO:
    return RunPathsVO(
        run_id=Uuid(),
        output_path=FilePath(value=str(scratch / "out.mp4")),
        workspace_path=FilePath(value=str(scratch)),
        log_path=FilePath(value=str(scratch / "evidence.jsonl")),
    )


def _prepared(request: RenderRequestVO, paths: RunPathsVO) -> RenderRequestVO:
    """Return the request the way the controller hands it to the pipeline."""
    return replace(
        request,
        output_path=paths.output_path,
        workspace_path=paths.workspace_path,
    )


def _wired(
    scratch: Path,
    pipeline: ISystemPipelineProtocol,
    *,
    stage_timeouts: SystemStageTimeouts | None = None,
    config: SystemConfigVO | None = None,
) -> tuple[SystemOrchestrator, ScratchWorkspace, CollectingEvidence]:
    """Build a controller with real scratch paths and inspectable doubles."""
    controller = SystemOrchestrator(
        configuration=ServingConfig(config),
        workspace=(workspace := ScratchWorkspace(scratch)),
        progress=CapabilitiesSystemProgress(),
        evidence=(evidence := CollectingEvidence()),
        pipeline=pipeline,
        stage_timeouts=stage_timeouts,
    )
    return controller, workspace, evidence


def _onto_evidence(
    scratch: Path,
    pipeline: ISystemPipelineProtocol,
    evidence: ISystemEvidenceProtocol,
) -> SystemOrchestrator:
    """Build a controller onto a caller-supplied evidence sink."""
    return SystemOrchestrator(
        configuration=ServingConfig(),
        workspace=ScratchWorkspace(scratch),
        progress=CapabilitiesSystemProgress(),
        evidence=evidence,
        pipeline=pipeline,
    )


def _await(controller: SystemOrchestrator, run_id: Uuid) -> RunResultVO:
    """Bound-wait for one run and insist it reached a terminal state.

    Every test that starts a run has to call this: the worker is a non-daemon
    thread by design, so an abandoned run keeps the interpreter from exiting.
    """
    result = controller.wait_for_completion(run_id, timeout=Duration(seconds=10))
    assert result.state in _TERMINAL_STAGES, result.state
    return result


# ─── 2.5 / E1: a refused spawn must not wedge the controller ──────────
def test_refused_thread_spawn_releases_reservation_and_keeps_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A thread that cannot start rolls its history back and frees the controller."""
    controller, _, evidence = _wired(tmp_path, StagedPipeline(("completed",)))
    first = controller.start_render(_request())
    assert _await(controller, first.run_id).state is PipelineStage.COMPLETED

    attempts = 0

    class RefusingThread(Thread):
        """Fail the first spawn only, so the test can prove recovery."""

        def start(self) -> None:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("can't start new thread")
            super().start()

    monkeypatch.setattr(orchestrator_module, "Thread", RefusingThread)
    with pytest.raises(RuntimeError, match="can't start new thread"):
        controller.start_render(_request())

    # The refused attempt left the completed run's result in place rather than
    # clearing history on the way out.
    assert controller.get_run_result(first.run_id) is not None
    assert controller.get_state(first.run_id) is PipelineStage.COMPLETED
    third = controller.start_render(_request())
    assert _await(controller, third.run_id).state is PipelineStage.COMPLETED
    # Every run that opened its evidence destination also released it, the
    # refused attempt included.
    assert len(evidence.initialized) == 3
    assert evidence.flushes == evidence.initialized


def test_active_run_rejects_a_second_request_before_any_spawn(
    tmp_path: Path,
) -> None:
    """While a run is active, a second start is a conflict, not a spawn attempt."""
    pipeline = StagedPipeline(("hold",))
    controller, _, _ = _wired(tmp_path, pipeline)
    handle = controller.start_render(_request())
    assert pipeline.entered
    with pytest.raises(SystemControllerError) as error:
        controller.start_render(_request())
    assert error.value.code is SystemErrorCode.ACTIVE_JOB_CONFLICT
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED


# ─── SYSTEM-06: terminal visibility and slot release are one step ─────
class TerminalSnapshotSink:
    """Record the instant a progress sink is told a run reached its terminal stage."""

    def __init__(self) -> None:
        self.terminal: list[float] = []

    def __call__(self, snapshot: ProgressSnapshotVO) -> None:
        if snapshot.progress.stage in _TERMINAL_STAGES:
            self.terminal.append(monotonic())


def test_cancel_window_release_is_atomic_with_the_terminal_publication(
    tmp_path: Path,
) -> None:
    """A cancel-then-retry and a cancel-then-start inside the cancel window succeed.

    SYSTEM-06 (DASH-05, live at `ac64495` and `ddf0f83`): the first Retry click
    ~250 ms after the Cancel click was refused 409 `ACTIVE_JOB_CONFLICT`
    `stage: cancelled` — the state was terminal to every surface while the slot
    was still claimed. The regression pin: the moment the progress sink observes
    the terminal stage, a retry and a fresh start must already be accepted,
    with no release window after the publication.
    """
    pipeline = StagedPipeline(("compositing", "hold"))
    controller, _, _ = _wired(tmp_path, pipeline)
    sink = TerminalSnapshotSink()
    handle = controller.start_render(_request(), progress_callback=sink)
    assert pipeline.entered
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED
    assert len(sink.terminal) == 1

    retry_start = monotonic()
    retried = controller.retry_render(handle.run_id)
    assert retry_start >= sink.terminal[0]
    assert _await(controller, retried.run_id).state is PipelineStage.CANCELLED

    fresh = controller.start_render(_request())
    assert _await(controller, fresh.run_id).state is PipelineStage.CANCELLED


# ─── 2.3 / E2: evidence is best effort and cannot decide the outcome ──
def test_unwritable_evidence_is_dropped_not_raised(tmp_path: Path) -> None:
    """A record that cannot land is reported to the log and skipped (E2)."""
    evidence = CapabilitiesSystemEvidence(CollectedAppLog())
    paths = ScratchWorkspace(tmp_path).prepare(Uuid(), _request(), SystemConfigVO())
    assert evidence.initialize(paths).value is True
    # Release the handle and make the destination unwritable: the next record
    # has to reopen, fail, report it, and drop the record.
    assert evidence.flush(paths.run_id).value is True
    Path(paths.log_path.value).chmod(0o400)
    snapshot = ProgressSnapshotVO(
        run_id=paths.run_id,
        progress=PipelineProgress(stage=PipelineStage.PLANNING),
    )
    assert evidence.record_progress(snapshot).value is True
    assert evidence.record_progress(snapshot).value is True
    Path(paths.log_path.value).chmod(0o600)
    assert Path(paths.log_path.value).read_text(encoding="utf-8") == ""


def test_run_evidence_carries_the_request_id_that_started_it(tmp_path: Path) -> None:
    """The worker thread rebinds the caller's id: a context var is not inherited.

    This is the whole point of the shared identifier (O-01): the records written
    while the request is long gone still name it.
    """
    evidence = CapabilitiesSystemEvidence(CollectedAppLog())
    controller = _onto_evidence(
        tmp_path,
        StagedPipeline(("planning", "compositing", "completed")),
        evidence,
    )
    token = bind_request_id("req-lifecycle-1")
    try:
        handle = controller.start_render(_request())
        result = _await(controller, handle.run_id)
    finally:
        reset_request_id(token)
    assert result.state is PipelineStage.COMPLETED
    log_path = evidence.log_path(handle.run_id)
    assert log_path is not None
    lines = Path(log_path.value).read_text(encoding="utf-8").splitlines()
    assert len(lines) >= 3
    assert all('"request_id": "req-lifecycle-1"' in line for line in lines)


def test_every_documented_in_flight_stage_is_observed_by_evidence(
    tmp_path: Path,
) -> None:
    """X-T2 / SYSTEM-03: the FRD claims every documented stage is observable.

    ANIMATING in particular was emitted by the real pipeline but seen by no
    test. Walk the full in-flight stage sequence through the controller and
    assert the evidence sink actually captured each one, so a stage that stops
    reaching ``progress_callback`` reddens the gate.
    """
    controller, _, evidence = _wired(
        tmp_path,
        StagedPipeline(
            (
                "validating",
                "planning",
                "animating",
                "compositing",
                "encoding",
                "completed",
            )
        ),
    )
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.COMPLETED

    observed = [snapshot.progress.stage for snapshot in evidence.progress]
    for stage in (
        PipelineStage.VALIDATING,
        PipelineStage.PLANNING,
        PipelineStage.ANIMATING,
        PipelineStage.COMPOSITING,
        PipelineStage.ENCODING,
    ):
        assert stage in observed, f"{stage.value} never reached the evidence sink"
    # Emitted in script order, with ANIMATING captured between planning and compositing.
    assert observed.index(PipelineStage.ANIMATING) < observed.index(
        PipelineStage.COMPOSITING
    )


def test_run_without_a_bound_request_stays_untagged(tmp_path: Path) -> None:
    """No identifier is invented for a run nobody correlated (1.8)."""
    evidence = CapabilitiesSystemEvidence(CollectedAppLog())
    controller = _onto_evidence(
        tmp_path, StagedPipeline(("planning", "completed")), evidence
    )
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.COMPLETED
    log_path = evidence.log_path(handle.run_id)
    assert log_path is not None
    assert "request_id" not in Path(log_path.value).read_text(encoding="utf-8")


# ─── 2.4 / 2.10: terminal states flush evidence and reset progress ────
def test_terminal_run_flushes_evidence_and_forgets_progress(tmp_path: Path) -> None:
    """A finished run releases its evidence handle and its monotonic tracker."""
    progress = CapabilitiesSystemProgress()
    evidence = CollectingEvidence()
    controller = SystemOrchestrator(
        configuration=ServingConfig(),
        workspace=ScratchWorkspace(tmp_path),
        progress=progress,
        evidence=evidence,
        pipeline=StagedPipeline(("compositing", "completed")),
    )
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.COMPLETED
    assert evidence.flushes == [handle.run_id]
    # Monotonic tracking is forgotten, so a later low stage is not clamped to
    # the value the completed run reached.
    low = progress.snapshot(
        handle.run_id, PipelineProgress(stage=PipelineStage.VALIDATING)
    )
    assert low.percent == pytest.approx(100.0 / 6)


def test_cancellation_flushes_evidence_and_tags_the_cancel_code(
    tmp_path: Path,
) -> None:
    """Cancelling must not lose the records the run already wrote (2.4)."""
    pipeline = StagedPipeline(("compositing", "hold"))
    controller, _, evidence = _wired(tmp_path, pipeline)
    handle = controller.start_render(_request())
    assert pipeline.entered
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED
    assert evidence.flushes == [handle.run_id]
    assert SystemErrorCode.CANCELED_BY_CALLER.value in evidence.codes


def test_raising_progress_callback_does_not_fail_the_run(tmp_path: Path) -> None:
    """FR-004: a caller callback that raises is logged and cannot fail the render.

    The guard sits on the single internal emission path, so it covers every
    stage's callback delivery, not just the caller-facing one.
    """

    def poison(snapshot: ProgressSnapshotVO) -> None:
        raise RuntimeError("caller progress callback failure")

    controller, _, evidence = _wired(
        tmp_path, StagedPipeline(("planning", "compositing", "completed"))
    )
    handle = controller.start_render(_request(), progress_callback=poison)
    result = _await(controller, handle.run_id)
    assert result.state is PipelineStage.COMPLETED
    assert result.error is None
    # Evidence still recorded every emission the poisoned callback saw.
    assert len(evidence.progress) >= 4


# ─── 2.8 / R-03: stage budgets and the bounded wait ──────────────────
def test_stage_timeouts_defaults_are_generous_and_sum_to_the_run_budget() -> None:
    """The documented whole-run budget is the sum of the five stage budgets."""
    timeouts = SystemStageTimeouts()
    assert timeouts.for_stage(PipelineStage.COMPOSITING).seconds == 1800.0
    assert timeouts.for_stage(PipelineStage.IDLE).seconds == 0.0
    assert timeouts.total.seconds == pytest.approx(
        sum(getattr(timeouts, name).seconds for name in timeouts.STAGED)
    )
    assert timeouts.total.seconds >= 5400.0
    with pytest.raises(ValueError, match="must be positive"):
        SystemStageTimeouts(planning=Duration(seconds=0.0))


def test_wait_for_completion_is_bounded_by_the_run_budget(tmp_path: Path) -> None:
    """A wedged worker that stops emitting cannot hang its caller (E4)."""
    tiny = SystemStageTimeouts(
        validating=Duration(seconds=0.05),
        planning=Duration(seconds=0.05),
        animating=Duration(seconds=0.05),
        compositing=Duration(seconds=0.05),
        encoding=Duration(seconds=0.05),
    )
    pipeline = StagedPipeline(("hold", "completed"), hold_seconds=30.0)
    controller, _, _ = _wired(tmp_path, pipeline, stage_timeouts=tiny)
    handle = controller.start_render(_request())
    assert pipeline.entered
    started = monotonic()
    with pytest.raises(PipelineTimeoutError) as error:
        controller.wait_for_completion(handle.run_id)
    assert isinstance(error.value, TimeoutError)
    assert monotonic() - started < 5.0
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED


def test_explicit_wait_timeout_still_wins_over_the_run_budget(tmp_path: Path) -> None:
    """A caller-supplied bound is honoured instead of the configured budget."""
    pipeline = StagedPipeline(("hold", "completed"), hold_seconds=5.0)
    controller, _, _ = _wired(tmp_path, pipeline)
    handle = controller.start_render(_request())
    assert pipeline.entered
    with pytest.raises(PipelineTimeoutError):
        controller.wait_for_completion(handle.run_id, timeout=Duration(seconds=0.2))
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED


def test_wedged_stage_fails_the_run_when_it_overspends_its_budget(
    tmp_path: Path,
) -> None:
    """A stage that keeps emitting past its budget ends the run (2.8)."""
    tiny = SystemStageTimeouts(compositing=Duration(seconds=0.05))
    pipeline = StagedPipeline(("compositing", "loop"))
    controller, _, _ = _wired(tmp_path, pipeline, stage_timeouts=tiny)
    handle = controller.start_render(_request())
    result = _await(controller, handle.run_id)
    assert result.state is PipelineStage.FAILED
    assert result.error is not None
    assert result.error.code is SystemErrorCode.COMPOSITING_FAILED
    assert "budget" in result.error.message.value


def test_an_advancing_stage_gets_its_own_budget(tmp_path: Path) -> None:
    """A stage must not be charged for time an earlier stage already spent."""
    per_stage = SystemStageTimeouts(
        validating=Duration(seconds=0.05),
        planning=Duration(seconds=0.05),
        animating=Duration(seconds=0.05),
        compositing=Duration(seconds=0.05),
        encoding=Duration(seconds=5.0),
    )
    pipeline = StagedPipeline(
        ("planning", "hold", "compositing", "hold", "encoding", "completed")
    )
    controller, _, _ = _wired(tmp_path, pipeline, stage_timeouts=per_stage)
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.COMPLETED


# ─── 2.7 / O-02: failures keep their code and retry re-validates ─────
def test_failure_keeps_a_structured_controller_code(tmp_path: Path) -> None:
    """A conflict raised mid-run must not be relabelled from its stage (BF-3)."""
    controller, _, evidence = _wired(tmp_path, ConflictedPipeline())
    handle = controller.start_render(_request())
    result = _await(controller, handle.run_id)
    assert result.state is PipelineStage.FAILED
    assert result.error is not None
    assert result.error.code is SystemErrorCode.ACTIVE_JOB_CONFLICT
    assert evidence.codes[-1] == SystemErrorCode.ACTIVE_JOB_CONFLICT.value
    assert evidence.stages[-1] == PipelineStage.COMPOSITING.value


def test_reservation_loss_surfaces_as_a_controller_conflict() -> None:
    """The compositor's one-video rule maps onto ACTIVE_JOB_CONFLICT (2.6)."""

    class ReservedCompositor(CompositorAggregate, CompositorCapabilitySeamProtocol):
        """Refuse the scene because another video already holds the run."""

        def execute(self, request):
            del request
            raise NotImplementedError

        def set_progress_callback(self, callback) -> None:
            del callback

        @property
        def active(self) -> bool:
            return True

        @property
        def stage(self) -> PipelineStage:
            return PipelineStage.COMPOSITING

        def prepare_scene(self, psd_path: Path, work_dir: Path):
            del psd_path, work_dir
            raise RunReservationError(
                "A compositor pipeline already processes one video"
            )

        def iter_frames(self, scene) -> Iterator[object]:
            del scene
            return iter(())

        def cancel(self) -> None:
            return None

    class UnreachedRenderer(RendererAggregate, RendererCapabilitySeamProtocol):
        """Prove the mapping happens before the renderer is touched."""

        def execute(self, request):
            del request
            raise NotImplementedError

        def set_progress_callback(self, callback) -> None:
            del callback

        @property
        def active(self) -> bool:
            return False

        def render_video(self, **kwargs):
            del kwargs
            raise AssertionError("the renderer must not be reached")

        def cancel(self) -> None:
            return None

    pipeline = CapabilitiesSystemPipeline(
        compositor=ReservedCompositor(), renderer=UnreachedRenderer()
    )
    paths = _paths(Path("/scratch"))
    with pytest.raises(SystemControllerError) as error:
        pipeline.render(paths.run_id, _prepared(_request(), paths), lambda _: None)
    assert error.value.code is SystemErrorCode.ACTIVE_JOB_CONFLICT
    assert error.value.stage is PipelineStage.COMPOSITING


def test_retry_revalidates_the_input_before_planning(tmp_path: Path) -> None:
    """A retry must notice a PSD deleted since the failed run (2.7)."""
    controller, workspace, _ = _wired(tmp_path, StagedPipeline(("raise",)))
    first = controller.start_render(_request())
    assert _await(controller, first.run_id).state is PipelineStage.FAILED
    assert workspace.validations == 1
    second = controller.retry_render(first.run_id)
    assert _await(controller, second.run_id).state is PipelineStage.FAILED
    # Retry checks the request itself and then re-enters the start path, which
    # checks it again: three visits, none of them skipped.
    assert workspace.validations == 3
    assert workspace.preparations == 2


# ─── 2.11 / D-8: cleanup failure is recorded, not substituted ────────
def test_cleanup_failure_is_recorded_alongside_the_real_result(
    tmp_path: Path,
) -> None:
    """A surviving partial artifact is reported as CLEANUP_FAILED at its stage."""
    pipeline = StagedPipeline(("compositing", "raise"))
    controller, workspace, evidence = _wired(tmp_path, pipeline)
    workspace.cleanup_error = OSError("Resource busy: partial mp4")
    handle = controller.start_render(_request())
    result = _await(controller, handle.run_id)
    assert result.state is PipelineStage.FAILED
    assert result.error is not None
    assert result.error.code is SystemErrorCode.COMPOSITING_FAILED
    assert SystemErrorCode.CLEANUP_FAILED.value in evidence.codes
    position = evidence.codes.index(SystemErrorCode.CLEANUP_FAILED.value)
    assert evidence.stages[position] == result.error.stage.value
    assert workspace.cleanups == 1


def test_cleanup_failure_on_a_cancelled_run_reports_that_stage(tmp_path: Path) -> None:
    """The recorded stage is the run's real terminal stage, not a default."""
    pipeline = StagedPipeline(("compositing", "hold"))
    controller, workspace, evidence = _wired(tmp_path, pipeline)
    handle = controller.start_render(_request())
    assert pipeline.entered
    workspace.cleanup_error = OSError("Directory not empty")
    controller.cancel_render(handle.run_id)
    assert _await(controller, handle.run_id).state is PipelineStage.CANCELLED
    assert SystemErrorCode.CLEANUP_FAILED.value in evidence.codes
    position = evidence.codes.index(SystemErrorCode.CLEANUP_FAILED.value)
    assert evidence.stages[position] == PipelineStage.CANCELLED.value


def test_cleanup_is_skipped_when_the_configuration_turns_it_off(
    tmp_path: Path,
) -> None:
    """``cleanup_on_failure`` stays the single switch for artifact removal."""
    controller, workspace, _ = _wired(
        tmp_path,
        StagedPipeline(("raise",)),
        config=SystemConfigVO(cleanup_on_failure=False),
    )
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.FAILED
    assert workspace.cleanups == 0


def test_controller_stays_a_system_aggregate() -> None:
    """These lifecycle tests bind to the aggregate the surfaces depend on."""
    assert issubclass(SystemOrchestrator, SystemAggregate)


def test_terminal_publication_records_the_terminal_stage_in_evidence(
    tmp_path: Path,
) -> None:
    """F-1: the last evidence record is the terminal snapshot, not the pipeline's.

    A ``StagedPipeline`` that emits no terminal stage still ends with a
    ``COMPLETED`` record in the evidence sink, proving the record originates in
    ``_publish_terminal`` and not in the pipeline callback.
    """
    # "raise" then "completed" — the pipeline raises before the terminal stage;
    # the controller's unwind publishes COMPLETED through _publish_terminal.
    # Use a script that reaches the terminal via the controller, not the callback.
    pipeline = StagedPipeline(("planning",))
    evidence = CollectingEvidence()
    controller = SystemOrchestrator(
        configuration=ServingConfig(),
        workspace=ScratchWorkspace(tmp_path),
        progress=CapabilitiesSystemProgress(),
        evidence=evidence,
        pipeline=pipeline,
    )
    handle = controller.start_render(_request())
    assert _await(controller, handle.run_id).state is PipelineStage.COMPLETED
    # The last progress record must be the terminal COMPLETED snapshot written
    # by _publish_terminal, not a pipeline emission (the pipeline never emitted
    # a terminal stage in this script).
    assert len(evidence.progress) >= 2
    assert evidence.progress[-1].progress.stage is PipelineStage.COMPLETED
