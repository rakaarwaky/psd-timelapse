"""Contract coverage for the local PSD Timelapse API surface."""

from __future__ import annotations

from threading import Event
from time import sleep
from uuid import UUID

from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    FrameRate,
    Uuid,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.system.contract_system_pipeline_protocol import (
    SystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemConfigurationProtocol,
    SystemEvidenceProtocol,
    SystemWorkspaceProtocol,
)
from modules.shared.src.system.taxonomy_system_constant import WorkspaceInitResult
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
from modules.system.src.capabilities_system_progress import (
    CapabilitiesSystemProgress,
)


class FakeConfiguration(SystemConfigurationProtocol):
    def load(self) -> SystemConfigVO:
        return SystemConfigVO()


class FakeWorkspace(SystemWorkspaceProtocol):
    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        del request
        return ToggleVO(value=True)

    def prepare(self, run_id, request, config):
        del config
        return RunPathsVO(
            run_id=run_id,
            output_path=request.output_path or FilePath(value="/tmp/result.mp4"),
            workspace_path=request.workspace_path or FilePath(value="/tmp/work"),
            log_path=FilePath(value="/tmp/run-evidence.jsonl"),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        del paths, preserve_debug
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        del target_dir
        return {"workspace": "/tmp/.psdtimelapse"}


class FakeEvidence(SystemEvidenceProtocol):
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        del paths
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        del snapshot
        return ToggleVO(value=True)

    def record_error(self, run_id: Uuid, message: MessageVO) -> ToggleVO:
        del run_id, message
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        del run_id
        return None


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
            PipelineProgress(stage=PipelineStage.COMPOSITING, current=1, total=2)
        )
        if self.slow:
            while not self.cancelled.is_set():
                sleep(0.005)
            raise PipelineCancelledError("cancelled")
        progress_callback(
            PipelineProgress(stage=PipelineStage.ENCODING, current=2, total=2)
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


def _client(pipeline: FakePipeline) -> TestClient:
    orchestrator = SystemOrchestrator(
        configuration=FakeConfiguration(),
        workspace=FakeWorkspace(),
        progress=CapabilitiesSystemProgress(),
        evidence=FakeEvidence(),
        pipeline=pipeline,
    )
    controller = ApiController(orchestrator)
    return TestClient(controller.app)


def test_api_health_reports_idle() -> None:
    client = _client(FakePipeline())
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["state"] == PipelineStage.IDLE.value


def test_api_config_matches_prd_defaults() -> None:
    client = _client(FakePipeline())
    data = client.get("/api/config").json()
    assert data["width"] == 1080
    assert data["height"] == 1920
    assert data["fps"] == 30.0
    assert data["pixel_format"] == "yuv420p"


def test_api_start_render_returns_handle() -> None:
    client = _client(FakePipeline())
    response = client.post(
        "/api/renders", json={"input_path": "fixture.psd"}
    )
    assert response.status_code == 200
    body = response.json()
    assert UUID(body["run_id"])
    assert body["state"] == PipelineStage.VALIDATING.value


def test_api_rejects_second_active_render() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    client.post("/api/renders", json={"input_path": "fixture.psd"})
    response = client.post("/api/renders", json={"input_path": "fixture.psd"})
    assert response.status_code == 409
    assert response.json()["detail"] is not None


def test_api_progress_and_result_after_slow_run() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    handle = client.post(
        "/api/renders", json={"input_path": "fixture.psd"}
    ).json()
    run_id = handle["run_id"]
    sleep(0.02)
    progress = client.get(f"/api/renders/{run_id}/progress").json()
    assert progress["stage"] in {s.value for s in PipelineStage}
    client.post(f"/api/renders/{run_id}/cancel")
    sleep(0.05)
    result = client.get(f"/api/renders/{run_id}").json()
    assert result["state"] == PipelineStage.CANCELLED.value


def test_api_unknown_run_returns_404() -> None:
    client = _client(FakePipeline())
    response = client.get(f"/api/renders/{UUID(int=0)}")
    assert response.status_code == 404


def test_api_invalid_run_id_returns_400() -> None:
    client = _client(FakePipeline())
    response = client.get("/api/renders/not-a-uuid")
    assert response.status_code == 400


__all__ = [
    "FakeConfiguration",
    "FakeEvidence",
    "FakePipeline",
    "FakeWorkspace",
]
