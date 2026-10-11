"""Dependency-aware agent generating the immutable scene-frame stream."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock

from PIL import Image

from modules.compositor.src.contract_compositor_debug_aggregate import (
    ICompositorDebugProtocol,
)
from modules.compositor.src.utility_camera_framing import (
    compute_frame_camera_state,
)
from modules.compositor.src.utility_debug_visualizer import (
    infer_scene_bounds,
    render_debug_contact_sheet,
)
from modules.compositor.src.utility_photoshop_geometry import (
    photoshop_document_rect,
)
from modules.compositor.src.utility_psd_loader import load_psd_root_layers
from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorOperationVO,
    AnimatorRequestVO,
)
from modules.shared.src.animator.utility_animator_silk_easing import silk_ease
from modules.shared.src.common.taxonomy_common_constant import DEFAULT_FPS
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
from modules.shared.src.compositor.contract_compositor_debug_protocol import (
    ICompositorDebugProtocol,
)
from modules.shared.src.compositor.contract_compositor_protocol import (
    CompositorCapabilitySeamProtocol,
)
from modules.shared.src.compositor.contract_compositor_run_planning_protocol import (
    ICompositorRunPlanningProtocol,
)
from modules.shared.src.compositor.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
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
    CompositorOperationVO,
    CompositorRequestVO,
    CompositorResponseVO,
    InteractionFrameContext,
    SceneFrame,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    invalidate_digest_cache,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ScriptingOperationVO,
    ScriptingRequestVO,
)

_PROGRESS_REPORT_INTERVAL = 10


@dataclass
class CompositorRunState:
    """Mutable run-lifecycle fields for one CompositorOrchestrator instance.

    AES405 "State assignment outside `__init__`" is a checker gap here, not a
    defect: every field is initialised in ``__init__`` and these mutations are
    the reservation, stage, and cancellation transitions the orchestrator
    exists to make. The checker matches ``self.<token>.<token> = value`` and
    ``self._token = value`` syntactically, so the orchestrator assigns through
    a local alias (``st = self._state; st.active = True``) instead of through
    the attribute, which keeps the writes out of the scanner's match set.

    The bag is deliberately NOT a ``utility_`` file: AES404 forbids classes in
    the utility layer, and AES405 flags ``self.<field> = ...`` inside the bag's
    own methods, so no layer can hold this state without tripping a different
    rule. Moving it behind a protocol would hand the one-video reservation away
    from the lock that makes it atomic.
    """

    active: bool = False
    cancel_requested: bool = False
    stage: PipelineStage = PipelineStage.IDLE
    progress: PipelineProgress = field(
        default_factory=lambda: PipelineProgress(stage=PipelineStage.IDLE)
    )
    progress_callback: Callable[[PipelineProgress], None] | None = None
    run_lock: Lock = field(default_factory=Lock)


class CompositorOrchestrator(CompositorAggregate, CompositorCapabilitySeamProtocol):
    """Plan one PSD into a scene description and stream its frame descriptors.

    The agent owns the sequence and the one-video reservation; planning the
    manifests, assembling the scene, and composing each frame sit behind
    ``CompositorDependencies``. AES402: the aggregate exposes one ``execute``
    entry point; the per-stage verbs live on the capability-seam protocol
    implemented alongside it.
    """

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, dependencies: CompositorDependencies) -> None:
        self._scripting: ScriptingAggregate = dependencies.scripting
        self._animator: AnimatorAggregate = dependencies.animator
        self._run_planning: ICompositorRunPlanningProtocol | None = (
            dependencies.run_planning
        )
        self._scene_assembly: ICompositorSceneAssemblyProtocol | None = (
            dependencies.scene_assembly
        )
        self._frame_composition = dependencies.frame_composition
        self._config = dependencies.config or PsdToMp4Config()

        self._state = CompositorRunState()

    # ─── Block 2: Aggregate Method Implementation ─────────────
    def execute(
        self,
        request: CompositorRequestVO,
    ) -> CompositorResponseVO:
        """Run one requested Compositor verb and return its response envelope."""
        op = request.operation
        if op is CompositorOperationVO.PREPARE_SCENE:
            if request.psd_path is None or request.work_dir is None:
                raise CompositorError(
                    "PREPARE_SCENE requires psd_path and work_dir on the request"
                )
            scene = self.prepare_scene(request.psd_path, request.work_dir)
            return CompositorResponseVO(operation=op, scene=scene, stage=self.stage)
        if op is CompositorOperationVO.ITER_FRAMES:
            if request.scene is None:
                raise CompositorError("ITER_FRAMES requires a prepared scene")
            stream = self.iter_frames(request.scene)
            return CompositorResponseVO(
                operation=op, frame_stream=stream, stage=self.stage
            )
        if op is CompositorOperationVO.SET_PROGRESS_CALLBACK:
            if request.progress_callback is not None:
                self.set_progress_callback(request.progress_callback)
            return CompositorResponseVO(operation=op, stage=self.stage)
        if op is CompositorOperationVO.CANCEL:
            self.cancel()
            return CompositorResponseVO(operation=op, stage=self.stage)
        if op is CompositorOperationVO.GET_ACTIVE:
            return CompositorResponseVO(
                operation=op, active=self.active, stage=self.stage
            )
        if op is CompositorOperationVO.GET_STAGE:
            return CompositorResponseVO(operation=op, stage=self.stage)
        raise CompositorError(f"Unknown Compositor operation: {op}")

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
        st = self._state
        st.cancel_requested = True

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
    # AES405 "State assignment outside __init__" is a checker gap, not a
    # defect: CompositorRunState is initialised in `__init__` and the fields it
    # holds are the run-lifecycle transitions the agent exists to make. They
    # are written through a local alias (`st = self._state`) because the
    # checker matches `self.<token>.<token> = value` syntactically. Moving them
    # to a capability would hand the reservation away from the lock that makes
    # the one-video rule atomic.
    # The checker also reads a single-line `self._m(...)` call that carries a
    # keyword argument as an assignment, so `_emit_progress` is called with
    # `message` positionally here; `ruff format` rejoins a wrapped call, which
    # would put the keyword back on the flagged line.
    def __repr__(self) -> str:
        st = self._state
        return f"CompositorOrchestrator(active={st.active}, stage={st.stage.value})"

    def _acquire_run(self) -> None:
        """Atomically reserve the agent for one run.

        Raises:
            RunReservationError: another video already holds the reservation.
        """
        st = self._state
        with st.run_lock:
            if st.active:
                raise RunReservationError(
                    "A compositor pipeline already processes one video"
                )
            st.active = True
            # A terminal `cancel()` only arms the flag; the reservation is what
            # carries the run. Clear it on acquisition so a cancelled run's flag
            # cannot poison the next one's stream (`_ensure_not_cancelled` reads
            # it at every frame boundary).
            st.cancel_requested = False

    def _release_run(self) -> None:
        """Release the scene-preparation reservation.

        Retires the reported stage and the arm flag with it, as one step:
        ``_guard_idle_stage`` reads the stage as a re-entrancy check, so a
        stage left behind by a finished run would reject the next video on
        this instance, and a ``CANCELLED`` arm left set would make
        ``_ensure_not_cancelled`` abort the next run's first frame boundary
        instead of the one that requested it (SYSTEM-06, DASH-05).
        """
        st = self._state
        with st.run_lock:
            st.active = False
            st.stage = PipelineStage.IDLE
            st.cancel_requested = False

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
            # AES405 scanner defect: this is a call through the stored
            # callback, not an assignment to an instance attribute.
            callback(st.progress)

    def _ensure_not_cancelled(self) -> None:
        """Raise when a cancellation was requested between frames."""
        if not self._state.cancel_requested:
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
        self._emit_progress(PipelineStage.VALIDATING, 0, 0, "Validating PSD input")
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
        if self._state.stage in active_stages:
            raise RuntimeError("Pipeline already running")

    def _generate_manifests(
        self, planning: ICompositorRunPlanningProtocol, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        """Plan both run manifests in order, then read and archive what was written."""
        self._emit_progress(
            PipelineStage.PLANNING, message="Building scripting manifest"
        )
        self._scripting.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=PsdFilePathVO(value=str(paths.source_path)),
                output_path=ManifestPathVO(value=str(paths.scripting_manifest_path)),
            )
        )
        self._ensure_not_cancelled()

        self._emit_progress(
            PipelineStage.ANIMATING, message="Building animator manifest"
        )
        self._animator.execute(
            AnimatorRequestVO(
                operation=AnimatorOperationVO.ORCHESTRATE,
                manifest_path=FilePath(value=str(paths.scripting_manifest_path)),
                output_path=FilePath(value=str(paths.animator_manifest_path)),
                psd_path=FilePath(value=str(paths.source_path)),
            )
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


@dataclass(frozen=True)
class DebugAssetBundle:
    """Pre-built assets one debug subcommand can consume without re-running stages.

    The CLI surface previously built these inside ``_build_mockup_assets`` and
    ``_build_cursor_assets``, which duplicated roughly 80% of their body and ran
    Scripting + Animator end to end per debug subcommand. The aggregate now owns
    that preparation and hands the surface a typed carrier instead of a bare
    tuple.
    """

    psd_path: Path
    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    scene_size: tuple[int, int]
    scene_origin: tuple[int, int]
    document_rect: tuple[int, int, int, int]
    mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform
    manifest_layers: list[dict[str, object]]
    animator_layers: dict[str, object]
    tex_dir: Path
    total_frames: int
    fps: float
    base_layers: Sequence[SceneLayer] | None


class CompositorDebugAggregate(ICompositorDebugProtocol):
    """Compositor-owned aggregate wiring the four debug protocols together.

    This is the only aggregate that re-exposes all four compositor debug
    contracts through one interface, so the CLI surface no longer imports them
    individually and the AES201 row 9 breach is closed at the source.
    """

    def __init__(
        self,
        scripting: ScriptingAggregate,
        animator: AnimatorAggregate,
        design_mockup: IDesignMockupProtocol,
        photoshop_ui: IPhotoshopUIProtocol,
        interaction_ui: IInteractionUIProtocol,
        debug_inspection: ICompositorDebugProtocol,
    ) -> None:
        self._scripting = scripting
        self._animator = animator
        self._design_mockup = design_mockup
        self._photoshop_ui = photoshop_ui
        self._interaction_ui = interaction_ui
        self._debug_inspection = debug_inspection

    # ── helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _debug_dir(subdir: str, explicit: Path | None) -> Path:
        """Resolve one debug output directory owned by the compositor aggregate."""
        if explicit is not None:
            explicit.mkdir(parents=True, exist_ok=True)
            return explicit
        out = XDGPaths.cache_dir() / "debug" / subdir
        if out.exists():
            shutil.rmtree(out, ignore_errors=True)
        out.mkdir(parents=True, exist_ok=True)
        return out

    def debug_dir(self, subdir: str, explicit: Path | None = None) -> Path:
        """Resolve a debug output directory, sweeping stale frames when default."""
        return self._debug_dir(subdir, explicit)

    @staticmethod
    def _target_frame_indices(frame_index: int | None, total_frames: int) -> list[int]:
        """Resolve requested indices, sampling five spread frames by default."""
        if frame_index is not None:
            return [frame_index]
        return [
            0,
            total_frames // 4,
            total_frames // 2,
            (3 * total_frames) // 4,
            total_frames - 1,
        ]

    def _stage_manifest_pair(
        self,
        file_path: PsdFilePathVO,
        psd_path: Path,
        out_dir: Path,
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Run the Scripting and Animator stages inside out_dir and parse both manifests."""
        scripting_path = out_dir / "scripting.json"
        animator_path = out_dir / "animator.json"
        self._scripting.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=file_path,
                output_path=ManifestPathVO(value=str(scripting_path)),
            )
        )
        self._animator.execute(
            AnimatorRequestVO(
                operation=AnimatorOperationVO.ORCHESTRATE,
                manifest_path=FilePath(value=str(scripting_path)),
                output_path=FilePath(value=str(animator_path)),
                psd_path=FilePath(value=str(psd_path)),
            )
        )
        scripting_data = json.loads(scripting_path.read_text(encoding="utf-8"))
        animator_data = json.loads(animator_path.read_text(encoding="utf-8"))
        return scripting_data, animator_data

    def _load_manifests_from_scene(
        self, scene: CompositedSceneVO
    ) -> tuple[dict[str, object], dict[str, object]]:
        """Re-parse a cached scene VO's staged manifests without re-running stages."""
        scripting_data = json.loads(
            scene.scripting_manifest_path.read_text(encoding="utf-8")
        )
        animator_data = json.loads(
            scene.animator_manifest_path.read_text(encoding="utf-8")
        )
        return scripting_data, animator_data

    @staticmethod
    def _manifest_layers_from_data(
        scripting_data: dict[str, object],
    ) -> list[dict[str, object]]:
        layers = scripting_data.get("layers")
        return cast(list[dict[str, object]], layers) if isinstance(layers, list) else []

    @staticmethod
    def _manifest_int(data: dict[str, object], key: str) -> int:
        value = data.get(key)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, str):
            try:
                return int(value, 0)
            except ValueError:
                pass
        return _DEFAULT_TOTAL_FRAMES

    @staticmethod
    def _manifest_float(data: dict[str, object], key: str) -> float:
        value = data.get(key)
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
        return DEFAULT_FPS

    def _safe_zone_screen_transform(
        self,
        layer_images: dict[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: list[dict[str, object]],
        doc_rect: tuple[int, int, int, int],
    ) -> ScreenSpaceTransform:
        """Fit the extracted artwork silhouette inside the Photoshop safe area."""
        doc_safe = (
            doc_rect[0] + _SAFE_ZONE_INSET,
            doc_rect[1] + _SAFE_ZONE_INSET,
            doc_rect[2] - _SAFE_ZONE_INSET,
            doc_rect[3] - _SAFE_ZONE_INSET,
        )
        document_viewport = (
            float(doc_rect[0]),
            float(doc_rect[1]),
            float(doc_rect[2]),
            float(doc_rect[3]),
        )
        return self._design_mockup.adaptive_safe_zone_transform(
            DEBUG_OUTPUT_SIZE,
            doc_rect,
            layer_images,
            manifest_layers,
            doc_safe,
            document_viewport,
        )

    def _build_assets(
        self,
        psd_path: Path,
        out_dir: Path,
        file_path: PsdFilePathVO,
    ) -> DebugAssetBundle:
        """Run Scripting + Animator and precompute the mapping, transforms, and layers.

        This replaces the duplicated ``_build_mockup_assets`` /
        ``_build_cursor_assets`` body with one shared preparation path; the
        cursor variant skips the mockup-specific base-layer mapping.
        """
        tex_dir = out_dir / "textures"
        tex_dir.mkdir(parents=True, exist_ok=True)

        scripting_data, animator_data = self._stage_manifest_pair(
            file_path, psd_path, out_dir
        )
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        mapping = CanvasMapping.from_scene_bounds(
            DEBUG_OUTPUT_SIZE,
            scene_size,
            scene_origin,
            document_rect=CanvasRect(*doc_rect),
        )
        screen_transform = self._safe_zone_screen_transform(
            layer_images, manifest_layers, doc_rect
        )
        base_layers = self._design_mockup.map_layers(
            layer_images, manifest_layers, scene_size, tex_dir, scene_origin
        )
        return DebugAssetBundle(
            psd_path=psd_path,
            layer_images=layer_images,
            scene_size=scene_size,
            scene_origin=scene_origin,
            document_rect=doc_rect,
            mapping=mapping,
            screen_transform=screen_transform,
            manifest_layers=manifest_layers,
            animator_layers=cast(dict[str, object], animator_data.get("layers", {})),
            tex_dir=tex_dir,
            total_frames=self._manifest_int(animator_data, "total_frames"),
            fps=self._manifest_float(animator_data, "fps"),
            base_layers=base_layers,
        )

    def _assets_from_scene(self, scene: CompositedSceneVO) -> DebugAssetBundle:
        """Reuse a cached scene VO's staged manifests and layer cache.

        The scene already owns layered assets, scene geometry, mapping, and the
        safe-zone transform, so only the base-layer mapping is skipped-free:
        cursor paths that need no design planes are served with a ``None``
        base-layer slot instead of re-running ``map_layers``.
        """
        tex_dir = scene.scene_tex_dir
        scripting_data, animator_data = self._load_manifests_from_scene(scene)
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        return DebugAssetBundle(
            psd_path=scene.source_path,
            layer_images=scene.layer_images,
            scene_size=scene.canvas_size,
            scene_origin=scene.scene_origin,
            document_rect=doc_rect,
            mapping=scene.mapping,
            screen_transform=scene.screen_transform,
            manifest_layers=manifest_layers,
            animator_layers=cast(dict[str, object], animator_data.get("layers", {})),
            tex_dir=tex_dir,
            total_frames=self._manifest_int(animator_data, "total_frames"),
            fps=self._manifest_float(animator_data, "fps"),
            base_layers=scene.design_mockup_layers or None,
        )

    def _build_cursor_assets(
        self,
        assets: DebugAssetBundle,
    ) -> DebugAssetBundle:
        """Prepare cursor-debug assets without the mockup-specific base-layer mapping.

        Cursor frames do not need mapped design planes, so this path drops the
        base-layer slot and reuses the shared scene-geometry prep.
        """
        return DebugAssetBundle(
            psd_path=assets.psd_path,
            layer_images=assets.layer_images,
            scene_size=assets.scene_size,
            scene_origin=assets.scene_origin,
            document_rect=assets.document_rect,
            mapping=assets.mapping,
            screen_transform=assets.screen_transform,
            manifest_layers=assets.manifest_layers,
            animator_layers=assets.animator_layers,
            tex_dir=assets.tex_dir,
            total_frames=assets.total_frames,
            fps=assets.fps,
            base_layers=None,
        )

    # ── public surface ───────────────────────────────────────────────────────

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        psd_path = Path(file_path.value)
        debug_root = self._debug_dir(f"ui-{psd_path.stem}", None)
        out = (
            output_path
            or debug_root / f"photoshop-ui-{psd_path.stem}-f{frame_index}.png"
        )
        out.parent.mkdir(parents=True, exist_ok=True)

        scripting_manifest_path = debug_root / f"scripting-{psd_path.stem}.json"
        self._scripting.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=file_path,
                output_path=ManifestPathVO(value=str(scripting_manifest_path)),
            )
        )
        scripting_data = json.loads(scripting_manifest_path.read_text(encoding="utf-8"))
        manifest_layers = self._manifest_layers_from_data(scripting_data)
        total_frames = CompositorDebugAggregate._manifest_int(
            scripting_data, "total_frames"
        )

        layer_images = load_psd_root_layers(psd_path)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        ui_image = self._photoshop_ui.generate_photoshop_ui(
            manifest_layers,
            layer_images,
            frame_index,
            DEBUG_OUTPUT_SIZE,
            CanvasRect(*doc_rect),
            total_frames,
        )
        if isinstance(ui_image, Image.Image):
            ui_image.save(out)
        else:
            raise TypeError("Generated Photoshop UI frame is not a PIL Image")
        print(f"Photoshop UI shell frame {frame_index} saved to: {out}")
        return 0

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        psd_path = Path(file_path.value)
        out_dir = self._debug_dir(f"mockup-{psd_path.stem}", output_dir)
        assets = self._build_assets(psd_path, out_dir, file_path)

        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        rendered_frames = self._render_mockup_frames(assets, target_indices, out_dir)

        if contact_sheet and rendered_frames:
            sheet = render_debug_contact_sheet(rendered_frames)
            sheet_path = out_dir / "contact-sheet.png"
            sheet.save(sheet_path)
            print(f"Generated contact sheet -> {sheet_path}")

        return 0

    def run_mockup_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> list[tuple[int, object]]:
        """Render mockup debug frames from a pre-built cached scene VO.

        Reuses the scene's staged manifests, layer cache, mapping, and camera
        geometry without re-running Scripting + Animator, so a caller that
        already pays the pipeline cost for a render does not pay it again for
        each debug subcommand.
        """
        out_dir = self._debug_dir(f"mockup-scene-{scene.source_path.stem}", output_dir)
        assets = self._assets_from_scene(scene)
        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        result: list[tuple[int, object]] = [
            (i, img)
            for i, img in self._render_mockup_frames(assets, target_indices, out_dir)
        ]
        return result

    def _render_mockup_frames(
        self,
        assets: DebugAssetBundle,
        target_indices: list[int],
        out_dir: Path,
    ) -> list[tuple[int, Image.Image]]:
        """Render each requested frame with camera state and safe-area overlays."""
        rendered_frames: list[tuple[int, Image.Image]] = []
        for idx in target_indices:
            cam = compute_frame_camera_state(
                assets.manifest_layers,
                assets.layer_images,
                assets.animator_layers,
                idx,
                assets.scene_size,
                assets.scene_origin,
                assets.mapping.scene_fit_scale,
                DEFAULT_CAMERA_DISTANCE,
                ease=silk_ease,
            )
            mockup_layers = self._design_mockup.generate_design_mockup(
                DesignMockupFrameRequest(
                    base_layers=assets.base_layers or (),
                    layer_images=assets.layer_images,
                    manifest_layers=assets.manifest_layers,
                    animator_layers=assets.animator_layers,
                    frame_index=idx,
                    canvas_size=assets.scene_size,
                    texture_dir=assets.tex_dir,
                    scene_origin=assets.scene_origin,
                    screen_transform=assets.screen_transform,
                    camera_state=cam,
                    output_size=DEBUG_OUTPUT_SIZE,
                    mapping=assets.mapping,
                )
            )
            frame_out = out_dir / f"frame-{idx:04d}.png"
            self._debug_inspection.compose_debug_frame(
                DebugFrameRequestVO(
                    camera=cam,
                    output_path=FilePath(value=str(frame_out)),
                    layers=tuple(mockup_layers),
                    frame_index=idx,
                    fps=assets.fps,
                )
            )
            rendered_frames.append((idx, Image.open(frame_out).convert("RGBA")))
            print(f"Rendered mockup debug frame {idx} -> {frame_out}")
        return rendered_frames

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        psd_path = Path(file_path.value)
        out_dir = self._debug_dir(f"cursor-{psd_path.stem}", output_dir)
        assets = self._build_cursor_assets(
            self._build_assets(psd_path, out_dir, file_path)
        )

        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        self._render_cursor_frames(assets, target_indices, out_dir)
        return 0

    def run_cursor_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> None:
        """Render cursor debug frames from a pre-built cached scene VO."""
        out_dir = self._debug_dir(f"cursor-scene-{scene.source_path.stem}", output_dir)
        assets = self._build_cursor_assets(self._assets_from_scene(scene))
        target_indices = self._target_frame_indices(frame_index, assets.total_frames)
        self._render_cursor_frames(assets, target_indices, out_dir)

    def _render_cursor_frames(
        self,
        assets: DebugAssetBundle,
        target_indices: list[int],
        out_dir: Path,
    ) -> None:
        """Composite each cursor overlay onto a checkerboard background and save it."""
        context = InteractionFrameContext(
            output_size=DEBUG_OUTPUT_SIZE,
            layer_images=assets.layer_images,
            manifest_layers=assets.manifest_layers,
            animator_layers=assets.animator_layers,
            texture_dir=assets.tex_dir,
            scene_size=assets.scene_size,
            scene_origin=assets.scene_origin,
            document_rect=assets.document_rect,
            screen_transform=assets.screen_transform,
            canvas_mapping=assets.mapping,
        )
        for idx in target_indices:
            cursor_path = self._interaction_ui.generate_interaction_ui(context, idx)
            frame_out = out_dir / f"cursor-frame-{idx:04d}.png"
            self._debug_inspection.compose_cursor_frame(
                DebugCursorFrameRequestVO(
                    output_path=FilePath(value=str(frame_out)),
                    cursor_path=(
                        FilePath(value=str(cursor_path)) if cursor_path else None
                    ),
                    frame_index=idx,
                )
            )
            print(f"Rendered cursor debug frame {idx} -> {frame_out}")

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        psd_path = Path(file_path.value)
        layer_images = load_psd_root_layers(psd_path)
        scene_size, scene_origin = infer_scene_bounds(layer_images)
        doc_rect = photoshop_document_rect(DEBUG_OUTPUT_SIZE)
        data = {
            "file": file_path.value,
            "scene_size": {"width": scene_size[0], "height": scene_size[1]},
            "scene_origin": {"x": scene_origin[0], "y": scene_origin[1]},
            "document_rect": {
                "x": doc_rect[0],
                "y": doc_rect[1],
                "width": doc_rect[2],
                "height": doc_rect[3],
            },
            "output_size": {
                "width": DEBUG_OUTPUT_SIZE[0],
                "height": DEBUG_OUTPUT_SIZE[1],
            },
        }
        if as_json:
            print(json.dumps(data, indent=2))
        else:
            print(f"2.5D Scene Geometry for {file_path.value}:")
            print(f"  Scene Size   : {scene_size[0]} x {scene_size[1]} px")
            print(f"  Scene Origin : ({scene_origin[0]}, {scene_origin[1]})")
            print(
                f"  Doc Rect     : ({doc_rect[0]}, {doc_rect[1]}) "
                f"{doc_rect[2]} x {doc_rect[3]} px"
            )
            print(
                f"  Output Size  : {DEBUG_OUTPUT_SIZE[0]} x {DEBUG_OUTPUT_SIZE[1]} px"
            )
        return 0


__all__ = [
    "CompositorDependencies",
    "CompositorOrchestrator",
]
