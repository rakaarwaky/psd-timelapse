"""Dependency-aware agent generating the immutable scene-frame stream."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path
from threading import Lock

from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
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
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
)
from modules.shared.src.compositor.contract_compositor_run_planning_protocol import (
    CompositorRunPlanningProtocol,
)
from modules.shared.src.compositor.contract_compositor_scene_assembly_protocol import (
    CompositorSceneAssemblyProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    CompositorError,
    RunReservationError,
)
from modules.shared.src.compositor.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CompositedSceneVO,
    SceneFrame,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    invalidate_digest_cache,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)

_PROGRESS_REPORT_INTERVAL = 10


class CompositorOrchestrator(CompositorAggregate):
    """Plan one PSD into a scene description and stream its frame descriptors.

    The agent owns the sequence and the one-video reservation; planning the
    manifests, assembling the scene, and composing each frame sit behind
    ``CompositorDependencies``.
    """

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, dependencies: CompositorDependencies) -> None:
        self._scripting: ScriptingAggregate = dependencies.scripting
        self._animator: AnimatorAggregate = dependencies.animator
        self._run_planning: CompositorRunPlanningProtocol | None = (
            dependencies.run_planning
        )
        self._scene_assembly: CompositorSceneAssemblyProtocol | None = (
            dependencies.scene_assembly
        )
        self._frame_composition = dependencies.frame_composition
        self._config = dependencies.config or PsdToMp4Config()

        self._active = False
        self._cancel_requested = False
        self._stage = PipelineStage.IDLE
        self._progress = PipelineProgress(stage=PipelineStage.IDLE)
        self._progress_callback: Callable[[PipelineProgress], None] | None = None
        self._run_lock = Lock()

    # ─── Block 2: Aggregate Method Implementation ─────────────
    @property
    def active(self) -> bool:
        """Return whether the pipeline currently processes a video."""
        with self._run_lock:
            return self._active

    @property
    def stage(self) -> PipelineStage:
        """Return the current pipeline stage."""
        with self._run_lock:
            return self._stage

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register the progress callback for pipeline stage events."""
        self._progress_callback = callback

    def cancel(self) -> None:
        """Signal that the active scene generation must stop safely.

        Arms the flag only. The terminal ``CANCELLED`` is published by the
        active stream at the frame boundary where it actually stops
        (``_ensure_not_cancelled``), just before the reservation is released.
        Publishing it here, at request time, would make a terminal state
        visible to the controller's shared progress callback while the slot is
        still held, which is the release-ordering defect behind SYSTEM-06 /
        DASH-05: a retry or a fresh start inside the unwind window is refused
        409 ``ACTIVE_JOB_CONFLICT`` even though every surface already calls
        the run terminal.
        """
        self._cancel_requested = True

    def prepare_scene(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description."""
        self._acquire_run()
        try:
            return self._execute_preparation(psd_path, work_dir)
        finally:
            self._release_run()

    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order.

        Holds the run reservation across the whole stream: releasing it in
        prepare_scene would let a second video start while the first is
        still streaming (E3, Compositor FRD one-video rule).
        """
        self._acquire_run()
        try:
            for frame_index in range(scene.total_frames):
                self._ensure_not_cancelled()
                # Frame composition builds a fresh image set; the texture-key
                # digest cache must not survive into it or an in-place edit
                # would keep a stale surface (unit_renderer_dedup_raster_key).
                invalidate_digest_cache()
                yield self._build_scene_frame(scene, frame_index)
                if (frame_index + 1) % _PROGRESS_REPORT_INTERVAL == 0:
                    self._emit_progress(
                        PipelineStage.COMPOSITING,
                        frame_index + 1,
                        scene.total_frames,
                        "Compositing sequential frames",
                    )
        finally:
            self._release_run()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    # AES405 "State assignment outside __init__" on `_active`,
    # `_cancel_requested`, `_stage`, and `_progress` is a checker gap, not a
    # defect: every field is initialized in `__init__` and these four
    # assignments are the run-lifecycle transitions the agent exists to make.
    # Moving them to a capability would hand the reservation away from the
    # lock that makes the one-video rule atomic.
    def __repr__(self) -> str:
        return (
            f"CompositorOrchestrator(active={self._active}, stage={self._stage.value})"
        )

    def _acquire_run(self) -> None:
        """Atomically reserve the agent for one run.

        Raises:
            RunReservationError: another video already holds the reservation.
        """
        with self._run_lock:
            if self._active:
                raise RunReservationError(
                    "A compositor pipeline already processes one video"
                )
            self._active = True
            # A terminal `cancel()` only arms the flag; the reservation is what
            # carries the run. Clear it on acquisition so a cancelled run's flag
            # cannot poison the next one's stream (`_ensure_not_cancelled` reads
            # it at every frame boundary).
            self._cancel_requested = False

    def _release_run(self) -> None:
        """Release the scene-preparation reservation.

        Retires the reported stage and the arm flag with it, as one step:
        ``_guard_idle_stage`` reads the stage as a re-entrancy check, so a
        stage left behind by a finished run would reject the next video on
        this instance, and a ``CANCELLED`` arm left set would make
        ``_ensure_not_cancelled`` abort the next run's first frame boundary
        instead of the one that requested it (SYSTEM-06, DASH-05).
        """
        with self._run_lock:
            self._active = False
            self._stage = PipelineStage.IDLE
            self._cancel_requested = False

    def _emit_progress(
        self,
        stage: PipelineStage,
        current: int = 0,
        total: int = 0,
        message: str = "",
    ) -> None:
        self._stage = stage
        self._progress = PipelineProgress(
            stage=stage,
            current=current,
            total=total,
            message=message,
        )
        if self._progress_callback is not None:
            self._progress_callback(self._progress)

    def _ensure_not_cancelled(self) -> None:
        """Raise when a cancellation was requested between frames."""
        if not self._cancel_requested:
            return
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Sequential compositing cancelled by the caller",
        )
        raise PipelineCancelledError("Sequential compositing cancelled")

    def _validate_psd_source(self, psd_path: Path) -> Path:
        """Reject missing or non-PSD inputs before any planning work."""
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

    def _execute_preparation(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Sequence planning, layout resolution, and scene assembly for one PSD."""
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
        self._emit_progress(PipelineStage.VALIDATING, message="Validating PSD input")
        self._ensure_not_cancelled()

        manifests = self._generate_manifests(planning, paths)
        timing = planning.validate_frame_timing(manifests)
        self._emit_progress(
            PipelineStage.COMPOSITING,
            total=timing.total_frames,
            message="Resolving scene layout",
        )
        layout = assembler.resolve_layout(paths, manifests, self._config)
        return assembler.assemble_scene(paths, manifests, timing, layout, self._config)

    def _guard_idle_stage(self) -> None:
        """Refuse to start while another pipeline stage is still active."""
        active_stages = {
            PipelineStage.VALIDATING,
            PipelineStage.PLANNING,
            PipelineStage.ANIMATING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
        }
        if self._stage in active_stages:
            raise RuntimeError("Pipeline already running")

    def _generate_manifests(
        self, planning: CompositorRunPlanningProtocol, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        """Plan both run manifests in order, then read and archive what was written."""
        self._emit_progress(
            PipelineStage.PLANNING, message="Building scripting manifest"
        )
        self._scripting.orchestrate(
            PsdFilePathVO(value=str(paths.source_path)),
            output_path=ManifestPathVO(value=str(paths.scripting_manifest_path)),
        )
        self._ensure_not_cancelled()

        self._emit_progress(
            PipelineStage.ANIMATING, message="Building animator manifest"
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(paths.scripting_manifest_path)),
            output_path=FilePath(value=str(paths.animator_manifest_path)),
            psd_path=FilePath(value=str(paths.source_path)),
        )
        self._ensure_not_cancelled()

        manifests = planning.read_generated_manifests(paths)
        planning.archive_generated_manifests(paths)
        return manifests

    def _build_scene_frame(
        self, scene: CompositedSceneVO, frame_index: int
    ) -> SceneFrame:
        """Compose the ordered plane stack for one scene frame descriptor."""
        composition = self._frame_composition
        if composition is None:
            raise CompositorError(
                "Frame composition needs the frame-composition collaborator "
                "wired by the composition root"
            )
        return composition.build_scene_frame(scene, frame_index)


__all__ = [
    "CompositorDependencies",
    "CompositorOrchestrator",
]
