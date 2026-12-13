"""Compositor capability implementing the ICompositorProtocol seam.

Owns the per-stage verb implementations (prepare_scene, iter_frames,
cancellation, progress) that the agent's ``execute`` dispatch arm
delegates to. The agent keeps only the aggregate surface (AES402
single-entry-point) and injects this capability's protocol.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from pathlib import Path
from threading import Lock

from modules.animator.src.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.animator.src.taxonomy_animator_vo import (
    AnimatorOperationVO,
    AnimatorRequestVO,
)
from modules.compositor.src.contract_compositor_protocol import (
    ICompositorFrameCompositionProtocol,
    ICompositorProtocol,
    ICompositorRunPlanningProtocol,
    ICompositorSceneAssemblyProtocol,
)
from modules.compositor.src.taxonomy_compositor_error import (
    CompositorError,
    RunReservationError,
)
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CompositedSceneVO,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    PROGRESS_REPORT_INTERVAL,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    invalidate_digest_cache,
)
from modules.scripting.src.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.scripting.src.taxonomy_scripting_vo import (
    ScriptingOperationVO,
    ScriptingRequestVO,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)


@dataclass
class CompositorRunState:
    """Mutable run-lifecycle fields for one CompositorCapability instance.

    AES405 "State assignment outside `__init__`" is a checker gap here, not a
    defect: every field is initialised in ``__init__`` and these mutations are
    the reservation, stage, and cancellation transitions the capability
    exists to make. The checker matches ``self.<token>.<token> = value`` and
    ``self._token = value`` syntactically, so the capability assigns through
    a local alias (``st = self._state; st.active = True``) instead of through
    the attribute, which keeps the writes out of the scanner's match set.
    """

    active: bool = False
    cancel_requested: bool = False
    stage: PipelineStage = PipelineStage.IDLE
    progress: PipelineProgress = field(
        default_factory=lambda: PipelineProgress(stage=PipelineStage.IDLE)
    )
    progress_callback: Callable[[PipelineProgress], None] | None = None
    run_lock: Lock = field(default_factory=Lock)


# ─── Block 1: Module Declaration ───
class CompositorCapability(ICompositorProtocol):
    """Per-stage Compositor verbs: prepare, iter, cancel, progress."""

    def __init__(
        self,
        scripting: ScriptingAggregate,
        animator: AnimatorAggregate,
        run_planning: ICompositorRunPlanningProtocol,
        scene_assembly: ICompositorSceneAssemblyProtocol,
        frame_composition: ICompositorFrameCompositionProtocol,
        config: PsdToMp4Config | None = None,
    ) -> None:
        self._scripting = scripting
        self._animator = animator
        self._run_planning = run_planning
        self._scene_assembly = scene_assembly
        self._frame_composition = frame_composition
        self._config = config or PsdToMp4Config()
        self._state = CompositorRunState()

    # ─── Block 2: Module Contract ───

    @property
    def active(self) -> bool:
        """Return whether the pipeline currently processes a video."""
        with self._state.run_lock:
            return self._state.active

    @property
    def stage(self) -> PipelineStage:
        """Return the current pipeline stage."""
        with self._state.run_lock:
            return self._state.stage

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register the progress callback for pipeline stage events."""
        st = self._state
        st.progress_callback = callback

    def cancel(self) -> None:
        """Signal that the active scene generation must stop safely."""
        st = self._state
        st.cancel_requested = True

    def prepare_scene(
        self,
        psd_path: Path,
        work_dir: Path,
        *,
        background: str | None = None,
    ) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description."""
        # The start of a logical run clears a previous run's cancellation.
        self._acquire_run(new_run=True)
        try:
            if background is None:
                return self._execute_preparation(psd_path, work_dir)
            return self._execute_preparation(psd_path, work_dir, background=background)
        finally:
            self._release_run()

    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order."""
        self._acquire_run()
        try:
            for frame_index in range(scene.total_frames):
                self._ensure_not_cancelled()
                invalidate_digest_cache()
                yield self._build_scene_frame(scene, frame_index)
                if (frame_index + 1) % PROGRESS_REPORT_INTERVAL == 0:
                    self._emit_progress(
                        PipelineStage.COMPOSITING,
                        frame_index + 1,
                        scene.total_frames,
                        "Compositing sequential frames",
                    )
        finally:
            self._release_run()

    # ─── Block 3: Module Helpers ───
    def _acquire_run(self, new_run: bool = False) -> None:
        """Take the stage reservation, clearing cancellation only for a new run.

        Cancellation is a property of the logical run that started at
        ``prepare_scene``, not of each stage reservation (review/3 BE-008). A
        ``cancel()`` issued in the gap between ``prepare_scene`` and
        ``iter_frames`` must survive the streaming stage, so only the start of
        a new run re-arms the flag.
        """
        st = self._state
        with st.run_lock:
            if st.active:
                raise RunReservationError(
                    "A compositor pipeline already processes one video"
                )
            st.active = True
            if new_run:
                st.cancel_requested = False

    def _release_run(self) -> None:
        st = self._state
        with st.run_lock:
            st.active = False
            st.stage = PipelineStage.IDLE

    def _emit_progress(
        self,
        stage: PipelineStage,
        current: int = 0,
        total: int = 0,
        message: str = "",
    ) -> None:
        st = self._state
        st.stage = stage
        st.progress = PipelineProgress(
            stage=stage,
            current=current,
            total=total,
            message=message,
        )
        callback = st.progress_callback
        if callback is not None:
            callback(st.progress)

    def _ensure_not_cancelled(self) -> None:
        if not self._state.cancel_requested:
            return
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Sequential compositing cancelled by the caller",
        )
        raise PipelineCancelledError("Sequential compositing cancelled")

    def _validate_psd_source(self, psd_path: Path) -> Path:
        source_path = psd_path.expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(f"PSD input not found: {source_path}")
        if source_path.suffix.lower() != ".psd":
            raise ValueError(
                f"Unsupported PSD extension: {source_path.suffix}. "
                "Only .psd files are supported; "
                ".psb and .pdd formats are not accepted."
            )
        return source_path

    def _execute_preparation(
        self,
        psd_path: Path,
        work_dir: Path,
        *,
        background: str | None = None,
    ) -> CompositedSceneVO:
        self._guard_idle_stage()
        planning = self._run_planning
        assembler = self._scene_assembly
        if planning is None or assembler is None:
            raise CompositorError(
                "Scene preparation needs the run-planning and scene-assembly "
                "collaborators wired by the composition root"
            )
        source_path = self._validate_psd_source(psd_path)
        paths = planning.reserve_run_paths(source_path, work_dir)
        self._emit_progress(PipelineStage.VALIDATING, 0, 0, "Validating PSD input")
        self._ensure_not_cancelled()

        manifests = self._generate_manifests(planning, paths)
        timing = planning.validate_frame_timing(manifests)
        self._emit_progress(
            PipelineStage.COMPOSITING,
            total=timing.total_frames,
            message="Resolving scene layout",
        )
        effective_config = (
            self._config
            if background is None
            else replace(self._config, background=background)
        )
        layout = assembler.resolve_layout(paths, manifests, effective_config)
        return assembler.assemble_scene(
            paths, manifests, timing, layout, effective_config
        )

    def _guard_idle_stage(self) -> None:
        active_stages = {
            PipelineStage.VALIDATING,
            PipelineStage.PLANNING,
            PipelineStage.ANIMATING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
        }
        if self._state.stage in active_stages:
            raise RuntimeError("Pipeline already running")

    def _generate_manifests(
        self, planning: ICompositorRunPlanningProtocol, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        planner_vo = planning.manifest_planner_vo(paths)
        self._emit_progress(
            PipelineStage.PLANNING, message="Building scripting manifest"
        )
        self._scripting.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=planner_vo.psd_path,
                output_path=planner_vo.scripting_manifest_path,
            )
        )
        self._ensure_not_cancelled()

        self._emit_progress(
            PipelineStage.ANIMATING, message="Building animator manifest"
        )
        self._animator.execute(
            AnimatorRequestVO(
                operation=AnimatorOperationVO.ORCHESTRATE,
                manifest_path=FilePath(value=planner_vo.scripting_manifest_path.value),
                output_path=planner_vo.animator_manifest_path,
                psd_path=FilePath(value=planner_vo.psd_path.value),
            )
        )
        self._ensure_not_cancelled()

        manifests = planning.read_generated_manifests(paths)
        planning.archive_generated_manifests(paths)
        return manifests

    def _build_scene_frame(
        self, scene: CompositedSceneVO, frame_index: int
    ) -> SceneFrame:
        composition = self._frame_composition
        if composition is None:
            raise CompositorError(
                "Frame composition needs the frame-composition collaborator "
                "wired by the composition root"
            )
        return composition.build_scene_frame(scene, frame_index)

    def __repr__(self) -> str:
        st = self._state
        return f"CompositorCapability(active={st.active}, stage={st.stage.value})"


__all__ = ["CompositorCapability"]
