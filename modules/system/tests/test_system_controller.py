"""Unit and contract coverage for the local P0 System controller."""

from __future__ import annotations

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


class FakeConfiguration(SystemConfigurationProtocol):
    def __init__(self) -> None:
        self.config = SystemConfigVO()

    def load(self) -> SystemConfigVO:
        return self.config


class FakeWorkspace(SystemWorkspaceProtocol):
    def __init__(self) -> None:
        self.cleaned = False

    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        del request
        return ToggleVO(value=True)

    def prepare(
        self,
        run_id: Uuid,
        request: RenderRequestVO,
        config: SystemConfigVO,
    ) -> RunPathsVO:
        del config
        return RunPathsVO(
            run_id=run_id,
            output_path=request.output_path or FilePath(value="/tmp/result.mp4"),
            workspace_path=request.workspace_path or FilePath(value="/tmp/work"),
            log_path=FilePath(value="/tmp/run-evidence.jsonl"),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        del paths, preserve_debug
        self.cleaned = True
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        del target_dir
        return {"workspace": "/tmp/.psdtimelapse"}


class FakeEvidence(SystemEvidenceProtocol):
    def __init__(self) -> None:
        self.initialized = False
        self.snapshots: list[ProgressSnapshotVO] = []
        self.errors: list[MessageVO] = []

    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        del paths
        self.initialized = True
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        self.snapshots.append(snapshot)
        return ToggleVO(value=True)

    def record_error(self, run_id: Uuid, message: MessageVO) -> ToggleVO:
        del run_id
        self.errors.append(message)
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        del run_id
        return FilePath(value="/tmp/run-evidence.jsonl")


class FakePipeline(SystemPipelineProtocol):
    def __init__(self, slow: bool = False, fail_once: bool = False) -> None:
        self.slow = slow
        self.fail_once = fail_once
        self.cancelled = Event()
        self.started = Event()
        self.calls = 0

    @property
    def active(self) -> bool:
        return self.started.is_set() and not self.cancelled.is_set()

    def render(self, run_id, request, progress_callback):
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
            video_path=FilePath(value="/tmp/result.mp4"),
            scripting_manifest_path=FilePath(value="/tmp/scripting.json"),
            animator_manifest_path=FilePath(value="/tmp/animator.json"),
            total_frames=FrameCount(value=2),
            frame_rate=FrameRate(fps=30.0),
        )

    def cancel(self) -> ToggleVO:
        self.cancelled.set()
        return ToggleVO(value=True)


def _request() -> RenderRequestVO:
    return RenderRequestVO(input_path=PsdFilePathVO(value="fixture.psd"))


def _controller(
    pipeline: FakePipeline,
) -> tuple[SystemOrchestrator, FakeWorkspace, FakeEvidence]:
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
    configuration = CapabilitiesSystemConfiguration()
    assert isinstance(configuration, SystemConfigurationProtocol)
    config = configuration.load()
    assert config.output_size.width == 1080
    assert config.output_size.height == 1920
    assert config.frame_rate.fps == 30.0
    assert config.pixel_format.value == "yuv420p"


def test_progress_is_monotonic() -> None:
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
    controller, workspace, evidence = _controller(FakePipeline(slow=True))
    handle = controller.start_render(_request())
    sleep(0.02)
    assert controller.cancel_render(handle.run_id).value is True
    result = controller.wait_for_completion(handle.run_id)
    assert result.state is PipelineStage.CANCELLED
    assert workspace.cleaned is True
    assert evidence.errors


def test_controller_retry_uses_fresh_run_identity() -> None:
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
    controller, _, _ = _controller(FakePipeline())
    assert isinstance(controller, SystemAggregate)
    assert isinstance(FakePipeline(), SystemPipelineProtocol)


def test_controller_reports_idle_before_first_run() -> None:
    controller, _, _ = _controller(FakePipeline())
    assert controller.get_state() is PipelineStage.IDLE
    assert controller.get_progress().progress.stage is PipelineStage.IDLE


def test_system_root_does_not_require_redis() -> None:
    from modules.system.src.root_system_container import SystemContainer

    container = SystemContainer(pipeline=FakePipeline())
    assert isinstance(container.orchestrator, SystemAggregate)
    assert isinstance(container.pipeline, SystemPipelineProtocol)


def test_prepare_uses_per_psd_xdg_layout(tmp_path, monkeypatch) -> None:
    """Outputs follow <data_dir>/<stem>/{manifest/,log/,<stem>.mp4}."""
    from pathlib import Path

    from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
    from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
    from modules.shared.src.system.taxonomy_system_vo import (
        RenderRequestVO,
        SystemConfigVO,
    )
    from modules.system.src.capabilities_system_workspace import (
        CapabilitiesSystemWorkspace,
    )

    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    request = RenderRequestVO(
        input_path=PsdFilePathVO(value="art/sycan-pants.psd"),
        output_path=None,
    )
    config = SystemConfigVO(
        workspace_dir=FilePath(value=str(tmp_path / "ws")),
        output_dir=FilePath(value=str(tmp_path / "legacy-out")),
    )
    paths = CapabilitiesSystemWorkspace().prepare(
        Uuid(), request, config
    )

    psd_dir = XDGPaths.psd_output_dir("sycan-pants")
    log_path = Path(paths.log_path.value)
    assert Path(paths.output_path.value) == psd_dir / "sycan-pants.mp4"
    assert log_path.parent == psd_dir / "log"
    assert log_path.suffix == ".jsonl"
    assert (psd_dir / "log").is_dir()
