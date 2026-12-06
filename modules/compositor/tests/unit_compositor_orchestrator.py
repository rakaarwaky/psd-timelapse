from __future__ import annotations

from pathlib import Path
from threading import Event, Thread
from unittest.mock import MagicMock

import pytest

from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorOrchestrator,
)
from modules.compositor.src.capabilities_compositor_runner import (
    CompositorCapability,
)
from modules.compositor.src.contract_compositor_run_planning_protocol import (
    ICompositorRunPlanningProtocol,
    ManifestPlannerVO,
)
from modules.compositor.src.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
)
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
    SceneLayoutVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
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
from modules.shared.src.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
)
from modules.shared.src.taxonomy_compositor_error import (
    CompositorError,
    RunReservationError,
)


def _orchestrator() -> CompositorOrchestrator:
    """Build an agent with protocol-shaped test doubles."""
    dependencies = CompositorDependencies(
        scripting=MagicMock(),
        animator=MagicMock(),
        canvas_mapping=MagicMock(),
        interaction_ui=MagicMock(),
        photoshop_ui=MagicMock(),
        design_mockup=MagicMock(),
        camera_projection=MagicMock(),
    )
    capability = CompositorCapability(
        scripting=dependencies.scripting,
        animator=dependencies.animator,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        config=dependencies.config,
    )
    return _orchestrator_from_dependencies(dependencies, capability)


def _orchestrator_from_dependencies(
    dependencies: CompositorDependencies,
    capability: CompositorCapability,
) -> CompositorOrchestrator:
    return CompositorOrchestrator(
        capability=capability,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        camera_projection=dependencies.camera_projection,
        design_mockup=dependencies.design_mockup,
        canvas_mapping=dependencies.canvas_mapping,
    )


def _capability(orchestrator: CompositorOrchestrator) -> object:
    """Return the injected capability that now owns the private internals."""
    return orchestrator._capability


def test_orchestrator_implements_compositor_aggregate() -> None:
    orchestrator = _orchestrator()

    assert isinstance(orchestrator, CompositorAggregate)
    assert orchestrator.active is False
    assert orchestrator.stage.value == "idle"


def test_prepare_scene_reserves_and_releases_single_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator = _orchestrator()
    expected = object()

    def execute(_psd_path: Path, _work_dir: Path) -> object:
        assert orchestrator.active is True
        return expected

    monkeypatch.setattr(_capability(orchestrator), "_execute_preparation", execute)

    result = orchestrator.prepare_scene(
        tmp_path / "input.psd",
        tmp_path / "work",
    )

    assert result is expected
    assert orchestrator.active is False


def test_orchestrator_rejects_second_video_while_first_is_active(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator = _orchestrator()
    started = Event()
    release = Event()
    worker_error: list[BaseException] = []

    def blocking_execute(_psd_path: Path, _work_dir: Path) -> object:
        started.set()
        release.wait(timeout=5.0)
        return object()

    monkeypatch.setattr(
        _capability(orchestrator), "_execute_preparation", blocking_execute
    )

    def run_first() -> None:
        try:
            orchestrator.prepare_scene(
                tmp_path / "first.psd",
                tmp_path / "first-work",
            )
        except RuntimeError as error:
            worker_error.append(error)

    conflict: list[BaseException] = []

    thread = Thread(target=run_first)
    thread.start()
    assert started.wait(timeout=5.0)
    with pytest.raises(
        RunReservationError, match="already processes one video"
    ) as caught:
        orchestrator.prepare_scene(
            tmp_path / "second.psd",
            tmp_path / "second-work",
        )
    conflict.append(caught.value)
    release.set()
    thread.join(timeout=5.0)

    assert not worker_error
    assert orchestrator.active is False
    assert isinstance(conflict[0], RunReservationError)


def test_iter_frames_holds_the_reservation_for_the_whole_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A second video must not start while the first is still streaming (E3).

    Releasing after ``prepare_scene`` would have let two videos overlap for the
    whole encode, because the frames are what the renderer pulls.
    """
    orchestrator = _orchestrator()
    scene = MagicMock(total_frames=3)
    monkeypatch.setattr(
        _capability(orchestrator), "_build_scene_frame", lambda _scene, index: index
    )

    stream = orchestrator.iter_frames(scene)
    assert next(stream) == 0
    assert orchestrator.active is True
    with pytest.raises(RunReservationError, match="already processes one video"):
        orchestrator.prepare_scene(tmp_path / "second.psd", tmp_path / "second-work")

    assert list(stream) == [1, 2]
    assert orchestrator.active is False


def test_abandoned_frame_stream_releases_the_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Closing the generator mid-run must free the agent, not wedge it."""
    orchestrator = _orchestrator()
    scene = MagicMock(total_frames=5)
    monkeypatch.setattr(
        _capability(orchestrator), "_build_scene_frame", lambda _scene, index: index
    )
    stream = orchestrator.iter_frames(scene)
    next(stream)
    stream.close()
    assert orchestrator.active is False
    expected = object()
    monkeypatch.setattr(
        _capability(orchestrator), "_execute_preparation", lambda *_a: expected
    )
    assert (
        orchestrator.prepare_scene(tmp_path / "next.psd", tmp_path / "next-work")
        is expected
    )


def test_completed_video_leaves_no_stage_to_reject_the_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two videos must prepare on one orchestrator instance, back to back.

    ``_execute_preparation`` refuses to plan while a stage is active, so a stage
    that survived the first run's release rejected every later video on the same
    instance. A long-lived ``psd-api`` process holds one orchestrator, which made
    its second render fail with ``Pipeline already running`` forever.

    The stubs keep the real method's order — guard first, then report progress —
    because the guard runs inside ``_execute_preparation``, not in the wrapper.
    """
    orchestrator = _orchestrator()
    results = [object(), object()]
    prepared = iter(results)

    def prepare(_psd_path: Path, _work_dir: Path) -> object:
        cap = _capability(orchestrator)
        cap._guard_idle_stage()
        cap._emit_progress(PipelineStage.PLANNING, message="Planning layers")
        return next(prepared)

    monkeypatch.setattr(
        _capability(orchestrator), "_execute_preparation", prepare
    )

    first = orchestrator.prepare_scene(tmp_path / "first.psd", tmp_path / "first-work")
    assert orchestrator.stage is PipelineStage.IDLE

    second = orchestrator.prepare_scene(
        tmp_path / "second.psd", tmp_path / "second-work"
    )

    assert first is results[0]
    assert second is results[1]


def test_failed_video_leaves_no_stage_to_reject_the_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run that dies mid-stage must not wedge the instance either."""
    orchestrator = _orchestrator()

    def fail_halfway(_psd_path: Path, _work_dir: Path) -> object:
        cap = _capability(orchestrator)
        cap._guard_idle_stage()
        cap._emit_progress(PipelineStage.ANIMATING, message="Animating")
        raise PipelineCancelledError("mocked mid-run failure")

    monkeypatch.setattr(
        _capability(orchestrator), "_execute_preparation", fail_halfway
    )
    with pytest.raises(PipelineCancelledError):
        orchestrator.prepare_scene(tmp_path / "broken.psd", tmp_path / "broken-work")
    assert orchestrator.stage is PipelineStage.IDLE

    expected = object()

    def prepare(_psd_path: Path, _work_dir: Path) -> object:
        cap = _capability(orchestrator)
        cap._guard_idle_stage()
        return expected

    monkeypatch.setattr(_capability(orchestrator), "_execute_preparation", prepare)
    assert (
        orchestrator.prepare_scene(tmp_path / "next.psd", tmp_path / "next-work")
        is expected
    )


def test_guard_still_refuses_reentrant_preparation_during_a_run() -> None:
    """Retiring the stage on release must not disarm the re-entrancy guard."""
    orchestrator = _orchestrator()
    cap = _capability(orchestrator)
    cap._acquire_run()
    cap._emit_progress(PipelineStage.COMPOSITING, message="Compositing")

    with pytest.raises(RuntimeError, match="already running"):
        cap._guard_idle_stage()

    cap._release_run()
    cap._guard_idle_stage()


class _RecordingRunPlanning(ICompositorRunPlanningProtocol):
    """Run-planning double that logs each contract call the agent makes."""

    def __init__(self, order: list[str], paths: CompositorRunPathsVO) -> None:
        self._order = order
        self._paths = paths
        self.manifests = CompositorManifestsVO(
            scripting_layers=[{"name": "background", "visible": True}],
            animator_layers={"layers": [{"name": "background"}]},
            declared_total_frames=7,
            declared_fps=24.0,
        )
        self.timing = CompositorTimingVO(total_frames=7, fps=24.0)

    def reserve_run_paths(
        self, source_path: Path, work_dir: Path
    ) -> CompositorRunPathsVO:
        self._order.append("reserve")
        assert source_path == self._paths.source_path
        assert work_dir == self._paths.work_dir
        return self._paths

    def manifest_planner_vo(self, paths: CompositorRunPathsVO) -> ManifestPlannerVO:
        self._order.append("planner-vo")
        return ManifestPlannerVO(
            psd_path=PsdFilePathVO(value=str(paths.source_path)),
            scripting_manifest_path=ManifestPathVO(
                value=str(paths.scripting_manifest_path)
            ),
            animator_manifest_path=FilePath(value=str(paths.animator_manifest_path)),
        )

    def read_generated_manifests(
        self, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        self._order.append("read")
        assert paths is self._paths
        return self.manifests

    def archive_generated_manifests(self, paths: CompositorRunPathsVO) -> None:
        self._order.append("archive")
        assert paths is self._paths

    def validate_frame_timing(
        self, manifests: CompositorManifestsVO
    ) -> CompositorTimingVO:
        self._order.append("timing")
        assert manifests is self.manifests
        return self.timing


class _RecordingSceneAssembly(ICompositorSceneAssemblyProtocol):
    """Scene-assembly double that logs each contract call the agent makes."""

    def __init__(self, order: list[str], paths: CompositorRunPathsVO) -> None:
        self._order = order
        self._paths = paths
        self.layout = MagicMock(spec=SceneLayoutVO)
        self.scene = MagicMock(name="scene")

    def resolve_layout(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        config: object,
    ) -> SceneLayoutVO:
        self._order.append("resolve")
        assert paths is self._paths
        assert manifests.scripting_layers  # planned payload crossed the boundary
        return self.layout

    def assemble_scene(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        timing: CompositorTimingVO,
        layout: SceneLayoutVO,
        config: object,
    ) -> object:
        self._order.append("assemble")
        assert layout is self.layout
        assert timing.total_frames == 7
        return self.scene


def _prepared_orchestrator(
    tmp_path: Path, order: list[str]
) -> tuple[CompositorOrchestrator, CompositorRunPathsVO]:
    """Build an agent whose collaborators log their calls into ``order``."""
    source = tmp_path / "input.psd"
    source.write_bytes(b"8BPS")
    paths = CompositorRunPathsVO(
        source_path=source.resolve(),
        work_dir=tmp_path / "work",
        scene_tex_dir=tmp_path / "work" / "scene-textures",
        scripting_manifest_path=tmp_path / "work" / "scripting-manifest-input.json",
        animator_manifest_path=tmp_path / "work" / "animator-manifest-input.json",
    )
    scripting = MagicMock()
    scripting.execute.side_effect = lambda *_a, **_k: order.append("scripting")
    animator = MagicMock()
    animator.execute.side_effect = lambda *_a, **_k: order.append("animator")
    dependencies = CompositorDependencies(
        scripting=scripting,
        animator=animator,
        canvas_mapping=MagicMock(),
        interaction_ui=MagicMock(),
        photoshop_ui=MagicMock(),
        design_mockup=MagicMock(),
        camera_projection=MagicMock(),
        run_planning=_RecordingRunPlanning(order, paths),
        scene_assembly=_RecordingSceneAssembly(order, paths),
    )
    capability = CompositorCapability(
        scripting=dependencies.scripting,
        animator=dependencies.animator,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        config=dependencies.config,
    )
    orchestrator = _orchestrator_from_dependencies(dependencies, capability)
    return orchestrator, paths


def test_preparation_delegates_to_the_collaborators_in_contract_order(
    tmp_path: Path,
) -> None:
    """The agent only sequences work owned by the planning and assembly roles."""
    order: list[str] = []
    orchestrator, paths = _prepared_orchestrator(tmp_path, order)

    scene = orchestrator.prepare_scene(paths.source_path, paths.work_dir)

    assert order == [
        "reserve",
        "planner-vo",
        "scripting",
        "animator",
        "read",
        "archive",
        "timing",
        "resolve",
        "assemble",
    ]
    assert scene is not None
    assert orchestrator.active is False


def test_preparation_hands_the_reserved_paths_to_both_manifest_planners(
    tmp_path: Path,
) -> None:
    """Manifest outputs come from the run layout, not from agent-side naming."""
    order: list[str] = []
    orchestrator, paths = _prepared_orchestrator(tmp_path, order)

    orchestrator.prepare_scene(paths.source_path, paths.work_dir)

    cap = _capability(orchestrator)
    scripting_call = cap._scripting.execute.call_args
    animator_call = cap._animator.execute.call_args
    assert scripting_call.args[0].psd_path.value == str(paths.source_path)
    assert scripting_call.args[0].output_path.value == str(
        paths.scripting_manifest_path
    )
    assert animator_call.args[0].manifest_path.value == str(
        paths.scripting_manifest_path
    )
    assert animator_call.args[0].output_path.value == str(paths.animator_manifest_path)
    assert animator_call.args[0].psd_path.value == str(paths.source_path)


def test_preparation_reports_the_stage_sequence_and_frame_total(
    tmp_path: Path,
) -> None:
    """Reported stages stay in the pre-split order, including the frame count."""
    order: list[str] = []
    orchestrator, paths = _prepared_orchestrator(tmp_path, order)
    reports: list[PipelineProgress] = []
    orchestrator.set_progress_callback(reports.append)

    orchestrator.prepare_scene(paths.source_path, paths.work_dir)

    assert [report.stage for report in reports] == [
        PipelineStage.VALIDATING,
        PipelineStage.PLANNING,
        PipelineStage.ANIMATING,
        PipelineStage.COMPOSITING,
    ]
    layout_report = reports[-1]
    assert layout_report.total == 7
    assert layout_report.message == "Resolving scene layout"
    assert orchestrator.stage is PipelineStage.IDLE


def test_preparation_requires_the_wired_collaborators(tmp_path: Path) -> None:
    """An agent built without the split roles fails instead of doing the work."""
    source = tmp_path / "input.psd"
    source.write_bytes(b"8BPS")

    with pytest.raises(CompositorError, match="run-planning and scene-assembly"):
        _orchestrator().prepare_scene(source, tmp_path / "work")

    assert _orchestrator().stage is PipelineStage.IDLE


def test_frame_stream_reports_progress_every_tenth_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Frame streaming reports the throttled compositing progress it always did."""
    orchestrator = _orchestrator()
    monkeypatch.setattr(
        _capability(orchestrator), "_build_scene_frame", lambda _scene, index: index
    )
    reports: list[PipelineProgress] = []
    orchestrator.set_progress_callback(reports.append)

    frames = list(orchestrator.iter_frames(MagicMock(total_frames=21)))

    assert frames == list(range(21))
    assert [(r.stage, r.current, r.total) for r in reports] == [
        (PipelineStage.COMPOSITING, 10, 21),
        (PipelineStage.COMPOSITING, 20, 21),
    ]
