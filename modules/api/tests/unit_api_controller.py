"""Contract coverage for the local PSD Timelapse API surface."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from uuid import UUID

from fastapi.testclient import TestClient
from support_api_envelope import envelope as error_envelope

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import (
    Bounds,
    FilePath,
    FrameCount,
    FrameRate,
    Rect2D,
    Uuid,
)
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerId,
    LayerVO,
    PsdInfoVO,
    RevealStyleVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
    TimelineConfigVO,
)
from modules.shared.src.system.contract_system_pipeline_protocol import (
    ISystemPipelineProtocol,
)
from modules.shared.src.system.contract_system_services_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
    ISystemWorkspaceProtocol,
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


class FakeConfiguration(ISystemConfigurationProtocol):
    """Serve one fixed configuration, defaulting to the certified P0 spec."""

    def __init__(self, config: SystemConfigVO | None = None) -> None:
        self._config = config if config is not None else SystemConfigVO()

    def load(self) -> SystemConfigVO:
        return self._config


class FakeWorkspace(ISystemWorkspaceProtocol):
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


class FakeEvidence(ISystemEvidenceProtocol):
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        del paths
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        del snapshot
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        *,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        del run_id, message, code, stage
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        del run_id
        return None

    def flush(self, run_id: Uuid) -> ToggleVO:
        del run_id
        return ToggleVO(value=True)


class FakePipeline(ISystemPipelineProtocol):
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


def fake_layer(name: str) -> LayerVO:
    """Build one deterministic layer value object for transport tests."""
    return LayerVO(
        layer_id=LayerId(value=name),
        name=name,
        bounds=Bounds(x=0.0, y=0.0, width=8.0, height=8.0),
    )


class FakeScripting(ScriptingAggregate):
    """Deterministic Scripting stand-in for inspect transport tests."""

    def __init__(
        self,
        info: PsdInfoVO | None = None,
        layers: list[LayerVO] | None = None,
        classifications: list[LayerClassificationVO] | None = None,
        failure: Exception | None = None,
    ) -> None:
        self.info = info or PsdInfoVO(
            has_layers=True,
            width=8,
            height=8,
            layer_count=2,
            top_level_count=2,
        )
        self.layers = (
            layers
            if layers is not None
            else [
                fake_layer("backdrop"),
                fake_layer("foreground"),
            ]
        )
        self.classifications = (
            classifications
            if classifications is not None
            else [
                LayerClassificationVO(
                    category=layer.display_name,
                    reveal_style=RevealStyleVO.DRAG,
                )
                for layer in self.layers
            ]
        )
        self.failure = failure
        self.validated: list[str] = []

    def execute(self, request: ScriptingRequestVO) -> ScriptingResponseVO:
        """Dispatch the requested Scripting verb for API surface tests."""

        if self.failure is not None:
            raise self.failure
        op = request.operation
        if op is ScriptingOperationVO.VALIDATE_PSD:
            self.validated.append(request.psd_path.value)
            return ScriptingResponseVO(operation=op, psd_info=self.info)
        if op is ScriptingOperationVO.PARSE_PSD:
            return ScriptingResponseVO(operation=op, layers=list(self.layers))
        if op is ScriptingOperationVO.CLASSIFY_LAYERS:
            return ScriptingResponseVO(
                operation=op, classifications=list(self.classifications)
            )
        raise AssertionError(f"unexpected operation for API surface: {op}")

    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        self.validated.append(file_path.value)
        if self.failure is not None:
            raise self.failure
        return self.info

    def parse_psd(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
    ) -> list[LayerVO]:
        del file_path, options
        if self.failure is not None:
            raise self.failure
        return list(self.layers)

    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        del layers
        return list(self.classifications)

    def generate_timeline(
        self,
        layers: list[LayerVO],
        config: TimelineConfigVO | None = None,
    ) -> TimelineEntity:
        raise AssertionError(f"unused by the API surface: {layers} {config}")

    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
        layer_names: Mapping[str, str] | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
    ) -> ManifestPathVO:
        raise AssertionError(
            "unused by the API surface: "
            f"{timeline} {layer_bounds} {output_path} {psd_path} "
            f"{layer_names} {layer_visibility}"
        )

    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
        output_path: ManifestPathVO | None = None,
    ) -> ManifestPathVO:
        raise AssertionError(f"unused by the API surface: {file_path} {options}")


def build_controller(
    pipeline: FakePipeline,
    scripting: ScriptingAggregate,
    config: SystemConfigVO | None = None,
) -> tuple[ApiController, SystemOrchestrator]:
    """Wire one API surface onto a fresh System orchestrator."""
    orchestrator = SystemOrchestrator(
        configuration=FakeConfiguration(config),
        workspace=FakeWorkspace(),
        progress=CapabilitiesSystemProgress(),
        evidence=FakeEvidence(),
        pipeline=pipeline,
    )
    return ApiController(orchestrator=orchestrator, scripting=scripting), orchestrator


def _client(pipeline: FakePipeline, config: SystemConfigVO | None = None) -> TestClient:
    controller, _ = build_controller(pipeline, FakeScripting(), config)
    return TestClient(controller.app)


def _release_render(client: TestClient, run_id: str) -> None:
    """Cancel one started run and wait for its worker to finish.

    The System worker thread is non-daemon on purpose (an exiting process must
    not take FFmpeg down mid-encode), so a test that starts a run owns it until
    it is terminal: abandoning it keeps the interpreter from exiting at all.
    """
    client.post(f"/api/renders/{run_id}/cancel")
    deadline = monotonic() + 5.0
    while monotonic() < deadline:
        state = client.get(f"/api/renders/{run_id}").json().get("state")
        if state in {
            PipelineStage.CANCELLED.value,
            PipelineStage.FAILED.value,
            PipelineStage.COMPLETED.value,
        }:
            return
        sleep(0.005)
    raise AssertionError(f"run {run_id} never reached a terminal state")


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
    response = client.post("/api/renders", json={"input_path": "fixture.psd"})
    assert response.status_code == 200
    body = response.json()
    assert UUID(body["run_id"])
    assert body["state"] == PipelineStage.VALIDATING.value


def test_api_rejects_second_active_render() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    started = client.post("/api/renders", json={"input_path": "fixture.psd"}).json()
    response = client.post("/api/renders", json={"input_path": "fixture.psd"})
    assert response.status_code == 409
    error = error_envelope(response.json())
    assert error["code"] == "ACTIVE_JOB_CONFLICT"
    _release_render(client, started["run_id"])


def test_api_conflict_envelope_carries_stage() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    started = client.post("/api/renders", json={"input_path": "fixture.psd"}).json()
    response = client.post("/api/renders", json={"input_path": "fixture.psd"})
    error = error_envelope(response.json())
    assert error["stage"] in {stage.value for stage in PipelineStage}
    _release_render(client, started["run_id"])


def test_api_progress_and_result_after_slow_run() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    handle = client.post("/api/renders", json={"input_path": "fixture.psd"}).json()
    run_id = handle["run_id"]
    sleep(0.02)
    progress = client.get(f"/api/renders/{run_id}/progress").json()
    assert progress["stage"] in {s.value for s in PipelineStage}
    _release_render(client, run_id)
    result = client.get(f"/api/renders/{run_id}").json()
    assert result["state"] == PipelineStage.CANCELLED.value


def test_api_unknown_run_returns_404() -> None:
    client = _client(FakePipeline())
    response = client.get(f"/api/renders/{UUID(int=0)}")
    assert response.status_code == 404
    error = error_envelope(response.json())
    assert error["code"] == "RUN_NOT_FOUND"
    assert str(UUID(int=0)) in error["message"]


def test_api_unknown_run_progress_returns_404() -> None:
    pipeline = FakePipeline(slow=True)
    client = _client(pipeline)
    handle = client.post("/api/renders", json={"input_path": "fixture.psd"}).json()
    sleep(0.02)
    assert client.get(f"/api/renders/{handle['run_id']}/progress").status_code == 200
    response = client.get(f"/api/renders/{UUID(int=7)}/progress")
    assert response.status_code == 404
    assert error_envelope(response.json())["code"] == "RUN_NOT_FOUND"
    _release_render(client, handle["run_id"])


def test_api_invalid_run_id_returns_400() -> None:
    client = _client(FakePipeline())
    response = client.get("/api/renders/not-a-uuid")
    assert response.status_code == 400
    error = error_envelope(response.json())
    assert error["code"] == "REQUEST_INVALID"
    assert "not-a-uuid" in error["message"]


def test_api_invalid_run_id_on_all_run_routes() -> None:
    client = _client(FakePipeline())
    routes: tuple[tuple[str, str], ...] = (
        ("get", "/api/renders/oops"),
        ("get", "/api/renders/oops/progress"),
        ("post", "/api/renders/oops/cancel"),
        ("post", "/api/renders/oops/retry"),
        ("get", "/api/renders/oops/output"),
        ("get", "/api/renders/oops/output/meta"),
    )
    for method, path in routes:
        response = getattr(client, method)(path)
        assert response.status_code == 400, path
        error = error_envelope(response.json())
        assert error["code"] == "REQUEST_INVALID", path
        assert "oops" in error["message"], path


def test_api_malformed_body_returns_validation_envelope() -> None:
    client = _client(FakePipeline())
    response = client.post("/api/renders", json={})
    assert response.status_code == 400
    error = error_envelope(response.json())
    assert error["code"] == "REQUEST_INVALID"
    assert error["stage"] is None
    assert "field error" in error["message"]
    assert client.get("/api/health").json()["state"] == PipelineStage.IDLE.value


def test_api_retry_unknown_run_returns_structured_error() -> None:
    client = _client(FakePipeline())
    response = client.post(f"/api/renders/{UUID(int=3)}/retry")
    assert response.status_code in {404, 409}
    assert error_envelope(response.json())["code"]


def test_inspect_leaves_controller_state_untouched(tmp_path: Path) -> None:
    target = tmp_path / "fixture.psd"
    target.write_bytes(b"%PDSP")
    pipeline = FakePipeline()
    controller, orchestrator = build_controller(pipeline, FakeScripting())
    client = TestClient(controller.app)
    before = orchestrator.get_state()
    response = client.post("/api/inspect", json={"input_path": str(target)})
    assert response.status_code == 200
    assert orchestrator.get_state() is before
    assert pipeline.calls == 0
    assert client.get(f"/api/renders/{UUID(int=0)}").status_code == 404


def test_inspect_delegates_to_scripting_with_the_requested_path(tmp_path: Path) -> None:
    target = tmp_path / "any.psd"
    target.write_bytes(b"%PDSP")
    scripting = FakeScripting()
    controller, _ = build_controller(FakePipeline(), scripting)
    client = TestClient(controller.app)
    response = client.post("/api/inspect", json={"input_path": str(target)})
    assert response.status_code == 200
    assert scripting.validated == [str(target)]


__all__ = [
    "FakeConfiguration",
    "FakeEvidence",
    "FakePipeline",
    "FakeScripting",
    "FakeWorkspace",
    "build_controller",
    "error_envelope",
    "fake_layer",
]
