"""Unit and contract coverage for the local P0 System controller."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from threading import Event
from time import sleep

import pytest

from modules.shared.src.common.taxonomy_common_vo import (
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
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemConfigurationProtocol,
    SystemEvidenceProtocol,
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
    RunPathsVO,
    SystemConfigVO,
    SystemPipelineResultVO,
    ToggleVO,
)
from modules.system.src.agent_system_orchestrator import SystemOrchestrator
from modules.system.src.capabilities_system_configuration import (
    CapabilitiesSystemConfiguration,
)
from modules.system.src.capabilities_system_progress import CapabilitiesSystemProgress
from modules.system.src.capabilities_system_workspace import (
    CapabilitiesSystemWorkspace,
)
from modules.system.src.root_system_container import SystemContainer


def _placeholder_path(name: str) -> FilePath:
    """Return a writable temp-dir path placeholder for fake results."""
    return FilePath(value=str(Path(tempfile.gettempdir()) / name))


class FakeConfiguration(SystemConfigurationProtocol):
    """In-memory configuration service returning a fixed default config."""

    def __init__(self) -> None:
        self.config = SystemConfigVO()

    def load(self) -> SystemConfigVO:
        """Return the stored configuration."""
        return self.config


class FakeWorkspace(SystemWorkspaceProtocol):
    """In-memory workspace service that only records cleanup state."""

    def __init__(self) -> None:
        self.cleaned = False

    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        """Accept every requested input."""
        del request
        return ToggleVO(value=True)

    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        """Return placeholder run paths derived from the request."""
        del config
        return RunPathsVO(
            run_id=run_id,
            output_path=request.output_path or _placeholder_path("result.mp4"),
            workspace_path=request.workspace_path or _placeholder_path("work"),
            log_path=_placeholder_path("run-evidence.jsonl"),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        """Record that cleanup ran and report success."""
        del paths, preserve_debug
        self.cleaned = True
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        """Report a temp-dir-based workspace location."""
        del target_dir
        return {"workspace": str(Path(tempfile.gettempdir()) / ".psdtimelapse")}


class FakeEvidence(SystemEvidenceProtocol):
    """In-memory evidence sink collecting snapshots and errors."""

    def __init__(self) -> None:
        self.initialized = False
        self.snapshots: list[ProgressSnapshotVO] = []
        self.errors: list[MessageVO] = []
        self.error_codes: list[str] = []
        self.error_stages: list[str] = []
        self.flushed: list[Uuid] = []

    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        """Record initialization and report success."""
        del paths
        self.initialized = True
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        """Store one progress snapshot."""
        self.snapshots.append(snapshot)
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        *,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        """Store one error message with the code and stage it was tagged with."""
        self.errors.append(message)
        self.error_codes.append(code)
        self.error_stages.append(stage)
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        """Return a stable temp-dir evidence log path."""
        del run_id
        return _placeholder_path("run-evidence.jsonl")

    def flush(self, run_id: Uuid) -> ToggleVO:
        """Record that one run's destination was written out and released."""
        self.flushed.append(run_id)
        return ToggleVO(value=True)


class FakePipeline(SystemPipelineProtocol):
    """Scripted pipeline simulating success, failure, and slow cancel runs."""

    def __init__(self, slow: bool = False, fail_once: bool = False) -> None:
        self.slow = slow
        self.fail_once = fail_once
        self.cancelled = Event()
        self.started = Event()
        self.calls = 0

    @property
    def active(self) -> bool:
        """Whether the pipeline started and has not been cancelled."""
        return self.started.is_set() and not self.cancelled.is_set()

    def render(self, _run_id, request, progress_callback):
        """Emit scripted progress and return placeholder render artifacts."""
        del request
        self.calls += 1
        self.started.set()
        if self.fail_once and self.calls == 1:
            raise RuntimeError("simulated pipeline failure")
        progress_callback(
            PipelineProgress(
                stage=PipelineStage.COMPOSITING,
                current=1,
                total=2,
                message="Compositing",
            )
        )
        if self.slow:
            while not self.cancelled.is_set():
                sleep(0.005)
            raise PipelineCancelledError("cancelled")
        progress_callback(
            PipelineProgress(
                stage=PipelineStage.ENCODING,
                current=2,
                total=2,
                message="Encoding",
            )
        )
        return SystemPipelineResultVO(
            video_path=_placeholder_path("result.mp4"),
            scripting_manifest_path=_placeholder_path("scripting.json"),
            animator_manifest_path=_placeholder_path("animator.json"),
            total_frames=FrameCount(value=2),
            frame_rate=FrameRate(fps=30.0),
        )

    def cancel(self) -> ToggleVO:
        """Signal cancellation and report success."""
        self.cancelled.set()
        return ToggleVO(value=True)


def _request() -> RenderRequestVO:
    """Build a minimal render request pointing at a fixture PSD."""
    return RenderRequestVO(input_path=PsdFilePathVO(value="fixture.psd"))


def _controller(
    pipeline: FakePipeline,
) -> tuple[SystemOrchestrator, FakeWorkspace, FakeEvidence]:
    """Wire a controller with fakes and return it with its collaborators."""
    workspace = FakeWorkspace()
    evidence = FakeEvidence()
    controller = SystemOrchestrator(
        configuration=FakeConfiguration(),
        workspace=workspace,
        progress=CapabilitiesSystemProgress(),
        evidence=evidence,
        pipeline=pipeline,
    )
    return controller, workspace, evidence


def test_system_protocols_and_default_configuration() -> None:
    """Default config satisfies the protocol and matches P0 output specs."""
    configuration = CapabilitiesSystemConfiguration()
    assert isinstance(configuration, SystemConfigurationProtocol)
    config = configuration.load()
    assert config.output_size.width == 1080
    assert config.output_size.height == 1920
    assert config.frame_rate.fps == 30.0
    assert config.pixel_format.value == "yuv420p"


def test_default_config_paths_are_xdg_derived(tmp_path, monkeypatch) -> None:
    """Default output/workspace dirs resolve under the XDG data dir, never cwd."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.chdir(tmp_path)
    config = CapabilitiesSystemConfiguration().load()
    expected = str(tmp_path / "data" / "psd-timelapse")
    assert config.output_dir.value == expected
    assert config.workspace_dir.value == expected
    assert not config.output_dir.value.startswith("./")
    assert not (tmp_path / ".psdtimelapse").exists()


def test_config_file_overrides_still_win(tmp_path, monkeypatch) -> None:
    """An explicit output_dir in the JSON config beats the XDG default."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    config_file = tmp_path / "config.json"
    config_file.write_text(
        '{"output_dir": "/opt/explicit/out", "workspace_dir": "/opt/explicit/ws"}',
        encoding="utf-8",
    )
    config = CapabilitiesSystemConfiguration(
        config_path=FilePath(value=str(config_file))
    ).load()
    assert config.output_dir.value == "/opt/explicit/out"
    assert config.workspace_dir.value == "/opt/explicit/ws"


def test_system_config_vo_defaults_follow_xdg_env(tmp_path, monkeypatch) -> None:
    """The bare SystemConfigVO default factory reads XDG at construction."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "vo-data"))
    config = SystemConfigVO()
    assert config.output_dir.value == str(tmp_path / "vo-data" / "psd-timelapse")
    assert config.workspace_dir.value == str(tmp_path / "vo-data" / "psd-timelapse")


def test_progress_is_monotonic() -> None:
    """Later-stage snapshots never regress below earlier percentages."""
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()
    high = progress.snapshot(
        run_id,
        PipelineProgress(stage=PipelineStage.ENCODING, current=2, total=2),
    )
    low = progress.snapshot(
        run_id,
        PipelineProgress(stage=PipelineStage.COMPOSITING, current=0, total=2),
    )
    assert high.percent == low.percent
    assert low.percent == high.percent


def test_controller_rejects_second_active_run() -> None:
    """A second start while one run is active raises ACTIVE_JOB_CONFLICT."""
    controller, _, _ = _controller(FakePipeline(slow=True))
    handle = controller.start_render(_request())
    with pytest.raises(SystemControllerError) as error:
        controller.start_render(_request())
    assert error.value.code is SystemErrorCode.ACTIVE_JOB_CONFLICT
    assert controller.cancel_render(handle.run_id).value is True
    assert (
        controller.wait_for_completion(handle.run_id).state is PipelineStage.CANCELLED
    )


def test_controller_cancellation_cleans_partial_output() -> None:
    """Cancelling an active run cleans partial output and records an error."""
    controller, workspace, evidence = _controller(FakePipeline(slow=True))
    handle = controller.start_render(_request())
    sleep(0.02)
    assert controller.cancel_render(handle.run_id).value is True
    result = controller.wait_for_completion(handle.run_id)
    assert result.state is PipelineStage.CANCELLED
    assert workspace.cleaned is True
    assert evidence.errors


def test_controller_retry_uses_fresh_run_identity() -> None:
    """Retrying a failed run issues a fresh run id and completes."""
    controller, _, _ = _controller(FakePipeline(fail_once=True))
    first = controller.start_render(_request())
    failed = controller.wait_for_completion(first.run_id)
    assert failed.state is PipelineStage.FAILED
    second = controller.retry_render(first.run_id)
    succeeded = controller.wait_for_completion(second.run_id)
    assert second.run_id != first.run_id
    assert succeeded.state is PipelineStage.COMPLETED
    assert succeeded.completed is True


def test_controller_implements_system_aggregate() -> None:
    """Controller and pipeline satisfy their aggregate/protocol contracts."""
    controller, _, _ = _controller(FakePipeline())
    assert isinstance(controller, SystemAggregate)
    assert isinstance(FakePipeline(), SystemPipelineProtocol)


def test_controller_reports_idle_before_first_run() -> None:
    """Controller reports IDLE state and progress before any run starts."""
    controller, _, _ = _controller(FakePipeline())
    assert controller.get_state() is PipelineStage.IDLE
    assert controller.get_progress().progress.stage is PipelineStage.IDLE


def test_system_root_does_not_require_redis() -> None:
    """Composition root wires the controller without Redis dependencies."""
    container = SystemContainer(pipeline=FakePipeline())
    assert isinstance(container.orchestrator, SystemAggregate)
    assert isinstance(container.pipeline, SystemPipelineProtocol)


class FailingWorkspace(SystemWorkspaceProtocol):
    """Workspace double that can be scripted to raise specific exceptions."""

    def __init__(
        self,
        validate_error: Exception | None = None,
        prepare_error: Exception | None = None,
        cleanup_error: Exception | None = None,
    ) -> None:
        self._validate_error = validate_error
        self._prepare_error = prepare_error
        self._cleanup_error = cleanup_error
        self.cleaned = False

    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        del request
        if self._validate_error is not None:
            raise self._validate_error
        return ToggleVO(value=True)

    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        if self._prepare_error is not None:
            raise self._prepare_error
        return RunPathsVO(
            run_id=run_id,
            output_path=request.output_path or _placeholder_path("result.mp4"),
            workspace_path=request.workspace_path or _placeholder_path("work"),
            log_path=_placeholder_path("run-evidence.jsonl"),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        if self._cleanup_error is not None:
            raise self._cleanup_error
        self.cleaned = True
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        del target_dir
        return {"workspace": str(Path(tempfile.gettempdir()) / ".psdtimelapse")}


def _controller_with_workspace(
    pipeline: FakePipeline,
    workspace: SystemWorkspaceProtocol,
) -> tuple[SystemOrchestrator, FakeEvidence]:
    """Wire a controller with a custom workspace double."""
    evidence = FakeEvidence()
    controller = SystemOrchestrator(
        configuration=FakeConfiguration(),
        workspace=workspace,
        progress=CapabilitiesSystemProgress(),
        evidence=evidence,
        pipeline=pipeline,
    )
    return controller, evidence


def test_start_render_maps_missing_input_to_input_missing() -> None:
    """ERR-2: FileNotFoundError from validate_input maps to INPUT_MISSING."""
    ws = FailingWorkspace(
        validate_error=FileNotFoundError("PSD input not found: /absent.psd")
    )
    controller, _ = _controller_with_workspace(FakePipeline(), ws)
    with pytest.raises(SystemControllerError) as error:
        controller.start_render(_request())
    assert error.value.code is SystemErrorCode.INPUT_MISSING


def test_start_render_maps_extension_rejection_to_input_unsupported() -> None:
    """ERR-2: ValueError from validate_input maps to INPUT_UNSUPPORTED."""
    ws = FailingWorkspace(
        validate_error=ValueError("Unsupported PSD extension: .psb")
    )
    controller, _ = _controller_with_workspace(FakePipeline(), ws)
    with pytest.raises(SystemControllerError) as error:
        controller.start_render(_request())
    assert error.value.code is SystemErrorCode.INPUT_UNSUPPORTED


def test_start_render_maps_prepare_failure_to_output_unavailable() -> None:
    """ERR-2 / LI-1: OSError from prepare maps to OUTPUT_UNAVAILABLE, not INPUT_MISSING."""
    ws = FailingWorkspace(prepare_error=OSError("No space left on device"))
    controller, _ = _controller_with_workspace(FakePipeline(), ws)
    with pytest.raises(SystemControllerError) as error:
        controller.start_render(_request())
    assert error.value.code is SystemErrorCode.OUTPUT_UNAVAILABLE


def test_retry_render_maps_missing_input_structured() -> None:
    """ERR-3: retry_render re-validates; a deleted PSD raises SystemControllerError,
    not a raw FileNotFoundError leaking to the surface (FR-008)."""
    # Scripted workspace: first prepare succeeds (first run completes),
    # second validate_input fails (PSD deleted between runs).
    ws = FailingWorkspace()
    controller, _ = _controller_with_workspace(FakePipeline(), ws)
    first = controller.start_render(_request())
    controller.wait_for_completion(first.run_id)
    # Now simulate the PSD having been deleted: validate_input raises.
    ws._validate_error = FileNotFoundError("PSD input not found: fixture.psd")
    with pytest.raises(SystemControllerError) as error:
        controller.retry_render(first.run_id)
    assert error.value.code is SystemErrorCode.INPUT_MISSING


def test_non_oserror_cleanup_failure_still_publishes_terminal_and_records_cleanup_failed() -> None:
    """BF-2: a non-OSError cleanup failure must not prevent terminal publication;
    the run result is still published and CLEANUP_FAILED is recorded."""
    ws = FailingWorkspace(cleanup_error=RuntimeError("workspace double: unexpected"))
    controller, evidence = _controller_with_workspace(
        FakePipeline(fail_once=True), ws
    )
    handle = controller.start_render(_request())
    result = controller.wait_for_completion(handle.run_id)
    assert result.state is PipelineStage.FAILED
    assert SystemErrorCode.CLEANUP_FAILED.value in evidence.error_codes


def test_prepare_uses_per_psd_xdg_layout(tmp_path, monkeypatch) -> None:
    """Outputs follow <data_dir>/<stem>-<YYYY-MM-DD_HHhMMmSSs>/{manifest/,log/,<stem>.mp4}."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    request = RenderRequestVO(
        input_path=PsdFilePathVO(value="art/sycan-pants.psd"),
        output_path=None,
    )
    config = SystemConfigVO(
        workspace_dir=FilePath(value=str(tmp_path / "ws")),
        output_dir=FilePath(value=str(tmp_path / "legacy-out")),
    )
    paths = CapabilitiesSystemWorkspace().prepare(Uuid(), request, config)

    out_path = Path(paths.output_path.value)
    log_path = Path(paths.log_path.value)
    assert out_path.name == "sycan-pants.mp4"
    # New ISO-like run-folder timestamp: <stem>-<YYYY-MM-DD_HHhMMmSSs>
    assert re.fullmatch(
        r"sycan-pants-\d{4}-\d{2}-\d{2}_\d{2}h\d{2}m\d{2}s", out_path.parent.name
    )
    assert log_path.parent == out_path.parent / "log"
    assert log_path.suffix == ".jsonl"
    assert (out_path.parent / "log").is_dir()


def test_init_workspace_creates_psd_and_venv_symlinks(
    tmp_path: Path, monkeypatch
) -> None:
    """init_workspace links .psdtimelapse and .venv to XDG targets."""
    xdg_data = tmp_path / "share"
    monkeypatch.setenv("XDG_DATA_HOME", str(xdg_data))
    venv_dir = xdg_data / "psd-timelapse" / "venv"
    venv_dir.mkdir(parents=True)

    target_dir = tmp_path / "project"
    target_dir.mkdir()

    res = CapabilitiesSystemWorkspace().init_workspace(FilePath(value=str(target_dir)))
    assert "workspace" in res
    assert "venv" in res
    assert (target_dir / ".psdtimelapse").is_symlink()
    assert (target_dir / ".venv").is_symlink()
    assert (target_dir / ".gitignore").is_file()
    gitignore_content = (target_dir / ".gitignore").read_text()
    assert ".psdtimelapse" in gitignore_content
    assert ".venv" in gitignore_content
