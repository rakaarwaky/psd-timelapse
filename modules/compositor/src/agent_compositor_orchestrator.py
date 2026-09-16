"""Dependency-aware agent generating the immutable scene-frame stream."""

import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from threading import Lock
from typing import TypedDict

from modules.compositor.src.utility_manifest_archive import archive_run_manifests
from modules.compositor.src.utility_photoshop_geometry import (
    photoshop_document_rect,
)
from modules.compositor.src.utility_scene_planes import (
    build_document_canvas_plane,
    build_workspace_background_plane,
)
from modules.compositor.src.utility_texture_registry import (
    peek_texture,
    store_texture,
    with_inline_pixels,
)
from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
    PsdToMp4Config,
)
from modules.shared.src.compositor.contract_camera_projection_protocol import (
    CameraProjectionProtocol,
)
from modules.shared.src.compositor.contract_canvas_mapping_protocol import (
    CanvasMappingProtocol,
)
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.compositor.contract_design_mockup_protocol import (
    DesignMockupProtocol,
)
from modules.shared.src.compositor.contract_interaction_ui_protocol import (
    InteractionUIProtocol,
)
from modules.shared.src.compositor.contract_photoshop_ui_protocol import (
    PhotoshopUIProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
    DOCUMENT_SAFE_INSET_PX,
    UI_OVERSCAN_MARGIN,
    UI_PARALLAX_FACTOR,
    UI_ZOOM_FACTOR,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    RunReservationError,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    CanvasRect,
    CompositedSceneVO,
    InteractionFrameContext,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    ScreenSpaceTransform,
    Vector3,
)
from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)

_SCENE_TEXTURE_DIR = "scene-textures"
_PROGRESS_REPORT_INTERVAL = 10


@dataclass(frozen=True)
class CompositorDependencies:
    """Wiring bundle of every collaborator one Compositor aggregate needs."""

    scripting: ScriptingAggregate
    animator: AnimatorAggregate
    canvas_mapping: CanvasMappingProtocol
    interaction_ui: InteractionUIProtocol
    photoshop_ui: PhotoshopUIProtocol
    design_mockup: DesignMockupProtocol
    camera_projection: CameraProjectionProtocol
    config: PsdToMp4Config | None = None


class _SceneLayout(TypedDict):
    """Resolved scene geometry, mappings, and plane set for one run."""

    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    canvas_size: tuple[int, int]
    scene_origin: tuple[int, int]
    design_mockup_layers: tuple[SceneLayer, ...]
    runtime_document_rect: tuple[int, int, int, int]
    frame_mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform


class CompositorOrchestrator(CompositorAggregate):
    """Plan one PSD into a scene description and stream its frame descriptors."""

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, dependencies: CompositorDependencies) -> None:
        self._scripting = dependencies.scripting
        self._animator = dependencies.animator
        self._canvas_mapping = dependencies.canvas_mapping
        self._interaction_ui = dependencies.interaction_ui
        self._photoshop_ui = dependencies.photoshop_ui
        self._design_mockup = dependencies.design_mockup
        self._camera_projection = dependencies.camera_projection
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
        """Signal that the active scene generation must stop safely."""
        self._cancel_requested = True
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Cancel requested by caller",
        )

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
    def __repr__(self) -> str:
        return (
            f"CompositorOrchestrator(active={self._active}, "
            f"stage={self._stage.value})"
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

    def _release_run(self) -> None:
        """Release the scene-preparation reservation.

        Retires the reported stage with it: ``_guard_idle_stage`` reads the
        stage as a re-entrancy check, so a stage left behind by a finished run
        would reject the next video on this instance forever.
        """
        with self._run_lock:
            self._active = False
            self._stage = PipelineStage.IDLE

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

    def _execute_preparation(
        self, psd_path: Path, work_dir: Path
    ) -> CompositedSceneVO:
        """Run manifest planning and static scene assembly for one PSD source."""
        self._guard_idle_stage()
        source_path = self._validate_psd_source(psd_path)
        work_dir = work_dir.expanduser().resolve()
        work_dir.mkdir(parents=True, exist_ok=True)
        (work_dir / _SCENE_TEXTURE_DIR).mkdir(parents=True, exist_ok=True)
        self._cancel_requested = False
        self._emit_progress(PipelineStage.VALIDATING, message="Validating PSD input")
        self._ensure_not_cancelled()

        manifests = self._generate_manifests(source_path, work_dir)
        self._emit_progress(
            PipelineStage.COMPOSITING,
            total=manifests[4],
            message="Resolving scene layout",
        )
        layout = self._build_scene_layout(source_path, work_dir, manifests[2]["layers"])
        return self._assemble_scene(source_path, work_dir, manifests, layout)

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
        self, source_path: Path, work_dir: Path
    ) -> tuple[Path, Path, dict, dict, int, float]:
        """Plan scripting/animator manifests and validate their timing."""
        scripting_manifest_path = (
            work_dir / f"scripting-manifest-{source_path.stem}.json"
        )
        animator_manifest_path = (
            work_dir / f"animator-manifest-{source_path.stem}.json"
        )

        self._emit_progress(
            PipelineStage.PLANNING, message="Building scripting manifest"
        )
        self._scripting.orchestrate(
            PsdFilePathVO(value=str(source_path)),
            output_path=ManifestPathVO(value=str(scripting_manifest_path)),
        )
        self._ensure_not_cancelled()

        self._emit_progress(
            PipelineStage.ANIMATING, message="Building animator manifest"
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(scripting_manifest_path)),
            output_path=FilePath(value=str(animator_manifest_path)),
            psd_path=FilePath(value=str(source_path)),
        )
        self._ensure_not_cancelled()

        scripting_manifest, animator_manifest = self._parse_generated_manifests(
            scripting_manifest_path, animator_manifest_path
        )
        archive_run_manifests(
            source_path,
            scripting_manifest_path,
            animator_manifest_path,
            target_dir=work_dir,
        )
        total_frames, fps = self._validate_manifest_timing(animator_manifest)
        return (
            scripting_manifest_path,
            animator_manifest_path,
            scripting_manifest,
            animator_manifest,
            total_frames,
            fps,
        )

    @staticmethod
    def _validate_manifest_timing(animator_manifest: dict) -> tuple[int, float]:
        """Extract and validate frame count and FPS from animator manifest."""
        total_frames = int(animator_manifest["total_frames"])
        fps = float(animator_manifest["fps"])
        if total_frames <= 0 or fps <= 0:
            raise ValueError(
                "Animator manifest must contain positive frame count and FPS"
            )
        return total_frames, fps

    @staticmethod
    def _parse_generated_manifests(
        scripting_manifest_path: Path, animator_manifest_path: Path
    ) -> tuple[dict, dict]:
        """Read both manifest files and validate their layer structures."""
        try:
            animator_manifest = json.loads(
                animator_manifest_path.read_text(encoding="utf-8")
            )
            scripting_manifest = json.loads(
                scripting_manifest_path.read_text(encoding="utf-8")
            )
        except json.JSONDecodeError as error:
            raise ValueError(
                f"Pipeline manifest is not valid JSON "
                f"({error.msg}, line {error.lineno})"
            ) from error
        manifest_layers = scripting_manifest.get("layers")
        animator_layers = animator_manifest.get("layers")
        if not isinstance(manifest_layers, list) or not isinstance(
            animator_layers, dict
        ):
            raise TypeError("Pipeline manifests have incompatible layer structures")
        return scripting_manifest, animator_manifest

    def _build_scene_layout(
        self,
        source_path: Path,
        work_dir: Path,
        manifest_layers: list[dict],
    ) -> _SceneLayout:
        """Resolve scene geometry, mappings, planes, and safe-zone transform."""
        layer_images = self._design_mockup.load_psd_root_layers(source_path)
        canvas_size, scene_origin = self._design_mockup.infer_scene_space(layer_images)
        design_mockup_layers = self._design_mockup.map_layers(
            layer_images,
            manifest_layers,
            canvas_size,
            work_dir / _SCENE_TEXTURE_DIR,
            scene_origin,
        )
        runtime_document_rect = photoshop_document_rect(
            (self._config.width, self._config.height)
        )
        frame_mapping = self._canvas_mapping.build_canvas_mapping(
            (self._config.width, self._config.height),
            canvas_size,
            scene_origin,
            document_rect=CanvasRect(*runtime_document_rect),
        )
        screen_transform = self._compute_safe_zone_transform(
            runtime_document_rect, layer_images, manifest_layers
        )
        return _SceneLayout(
            layer_images=layer_images,
            canvas_size=canvas_size,
            scene_origin=scene_origin,
            design_mockup_layers=tuple(design_mockup_layers),
            runtime_document_rect=runtime_document_rect,
            frame_mapping=frame_mapping,
            screen_transform=screen_transform,
        )

    def _compute_safe_zone_transform(
        self,
        runtime_document_rect: tuple[int, int, int, int],
        layer_images: dict[str, tuple[tuple[int, int, int, int], object]],
        manifest_layers: list[dict],
    ) -> ScreenSpaceTransform:
        """Build the adaptive safe-zone transform from the document safe area."""
        document_safe = (
            runtime_document_rect[0] + DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[1] + DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[2] - DOCUMENT_SAFE_INSET_PX,
            runtime_document_rect[3] - DOCUMENT_SAFE_INSET_PX,
        )
        return self._design_mockup.adaptive_safe_zone_transform(
            (self._config.width, self._config.height),
            runtime_document_rect,
            layer_images,
            manifest_layers,
            (
                float(document_safe[0]),
                float(document_safe[1]),
                float(document_safe[2]),
                float(document_safe[3]),
            ),
            (
                float(runtime_document_rect[0]),
                float(runtime_document_rect[1]),
                float(runtime_document_rect[2]),
                float(runtime_document_rect[3]),
            ),
        )

    def _assemble_scene(
        self,
        source_path: Path,
        work_dir: Path,
        manifests: tuple[Path, Path, dict, dict, int, float],
        layout: _SceneLayout,
    ) -> CompositedSceneVO:
        """Build the immutable composited-scene value object."""
        mapping = layout["frame_mapping"]
        ui_scale = mapping.ui_scale
        camera_distance = DEFAULT_CAMERA_DISTANCE
        canvas_scale = mapping.output_plane_world_scale(plane_z=-100.0)
        background_plane, canvas_plane = self._store_base_planes(
            work_dir, canvas_scale
        )
        return CompositedSceneVO(
            source_path=source_path,
            scripting_manifest_path=manifests[0],
            animator_manifest_path=manifests[1],
            total_frames=manifests[4],
            fps=manifests[5],
            output_size=(self._config.width, self._config.height),
            scene_tex_dir=work_dir / _SCENE_TEXTURE_DIR,
            manifest_layers=manifests[2]["layers"],
            animator_layers=manifests[3]["layers"],
            layer_images=layout["layer_images"],
            canvas_size=layout["canvas_size"],
            scene_origin=layout["scene_origin"],
            design_mockup_layers=layout["design_mockup_layers"],
            background_plane=background_plane,
            canvas_plane=canvas_plane,
            runtime_document_rect=layout["runtime_document_rect"],
            doc_canvas_rect=CanvasRect(*layout["runtime_document_rect"]),
            screen_transform=layout["screen_transform"],
            mapping=mapping,
            camera_distance=camera_distance,
            scene_fit_scale=mapping.scene_fit_scale,
            ui_scale=ui_scale,
            canvas_scale=canvas_scale,
            interaction_scale=ui_scale,
        )

    def _store_base_planes(
        self, work_dir: Path, canvas_scale: float
    ) -> tuple[SceneLayer, SceneLayer]:
        """Persist and wrap the static background and document-canvas planes."""
        texture_dir = work_dir / _SCENE_TEXTURE_DIR
        output_size = (self._config.width, self._config.height)
        background_plane = build_workspace_background_plane(texture_dir, output_size)
        store_texture(background_plane.texture_path, background_plane.image_data)
        canvas_plane = build_document_canvas_plane(
            texture_dir, output_size, canvas_scale
        )
        store_texture(canvas_plane.texture_path, canvas_plane.image_data)
        return background_plane, canvas_plane

    def _build_scene_frame(
        self, scene: CompositedSceneVO, frame_index: int
    ) -> SceneFrame:
        """Compose the ordered plane stack for one scene frame descriptor."""
        # Step 1: Resolve the per-frame camera and design mockup planes.
        camera_state, frame_layers = self._resolve_camera_and_design_planes(
            scene, frame_index
        )
        # Step 2: Rescale the static background plane for the animated framing.
        background_plane = self._scaled_background_plane(scene, camera_state)
        # Step 3: Rescale and position the document canvas plane locked to camera.
        canvas_plane = self._scaled_camera_locked_plane(
            scene.canvas_plane, scene, camera_state, plane_z=-100.0
        )
        # Step 4: Render and wrap the UI shell and interaction overlay planes.
        ui_layer, interaction_layer = self._build_frame_overlays(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 5: Assemble the ordered plane stack into the immutable descriptor.
        return SceneFrame(
            layers=(
                background_plane,
                canvas_plane,
                *with_inline_pixels(frame_layers),
                ui_layer,
                interaction_layer,
            ),
            camera=camera_state,
            output_size=scene.output_size,
            frame_index=frame_index,
        )

    def _resolve_camera_and_design_planes(
        self, scene: CompositedSceneVO, frame_index: int
    ) -> tuple[CameraState, Sequence[SceneLayer]]:
        """Resolve the frame camera state and its design mockup planes."""
        ref_cam = CameraState(
            position=Vector3(0.0, 0.0, scene.camera_distance),
            target=Vector3(0.0, 0.0, 0.0),
            focal_length=DEFAULT_FOCAL_LENGTH,
        )
        design_scale = scene.mapping.safe_zone_world_scale(
            scene.screen_transform.pixels_per_scene,
            ref_cam,
        )
        # Step 1: Compute the animated camera state for this frame.
        camera_state = self._camera_projection.compute_frame_camera_state(
            scene.manifest_layers,
            scene.layer_images,
            scene.animator_layers,
            frame_index,
            scene.canvas_size,
            scene.scene_origin,
            design_scale,
            scene.camera_distance,
        )
        # Step 2: Map the design mockup planes against the resolved camera.
        frame_layers = self._design_mockup.generate_design_mockup(
            DesignMockupFrameRequest(
                base_layers=scene.design_mockup_layers,
                layer_images=scene.layer_images,
                manifest_layers=scene.manifest_layers,
                animator_layers=scene.animator_layers,
                frame_index=frame_index,
                canvas_size=scene.canvas_size,
                texture_dir=scene.scene_tex_dir,
                scene_origin=scene.scene_origin,
                screen_transform=scene.screen_transform,
                camera_state=camera_state,
                output_size=scene.output_size,
                mapping=scene.mapping,
            )
        )
        return camera_state, frame_layers

    def _scaled_background_plane(
        self, scene: CompositedSceneVO, camera_state: CameraState
    ) -> SceneLayer:
        """Rescale the static background plane to cover the projected frame."""
        # Step 1: Compute the full-frame background scale at its fixed depth.
        background_scale = self._camera_projection.plane_scale_for_full_frame(
            scene.output_size,
            camera_state,
            plane_z=-200.0,
        )
        # Step 2: Return the background plane re-scaled uniformly on X/Y.
        return replace(
            scene.background_plane,
            transform=self._scaled_plane_transform(
                scene.background_plane.transform, background_scale
            ),
        )

    def _scaled_camera_locked_plane(
        self,
        plane: SceneLayer,
        scene: CompositedSceneVO,
        camera_state: CameraState,
        plane_z: float,
    ) -> SceneLayer:
        """Rescale and position a screen-space plane locked to the perspective camera."""
        base_scale = scene.mapping.output_plane_world_scale(
            camera_state, plane_z=plane_z
        )
        cam_zoom_ratio = scene.camera_distance / max(1.0, camera_state.position.z)
        ui_zoom = 1.0 + (cam_zoom_ratio - 1.0) * UI_ZOOM_FACTOR
        scale = base_scale * ui_zoom
        pos_x = camera_state.position.x * (1.0 - UI_PARALLAX_FACTOR)
        pos_y = camera_state.position.y * (1.0 - UI_PARALLAX_FACTOR)
        return replace(
            plane,
            transform=SceneTransform(
                position=Vector3(pos_x, pos_y, plane_z),
                rotation=plane.transform.rotation,
                scale=Scale3(scale, scale, plane.transform.scale.z),
            ),
        )

    def _build_frame_overlays(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
    ) -> tuple[SceneLayer, SceneLayer]:
        """Render and wrap the Photoshop UI shell and interaction overlays."""
        # Step 1: Generate the Photoshop UI shell texture for this frame.
        ui_shell = self._photoshop_ui.generate_photoshop_ui(
            scene.manifest_layers,
            scene.layer_images,
            frame_index,
            scene.output_size,
            scene.doc_canvas_rect,
            scene.total_frames,
        )
        # Step 2: Generate the cursor/brush interaction overlay texture.
        interaction_path = self._build_interaction_overlay(
            scene, frame_index, camera_state, frame_layers
        )
        # Step 3: Wrap both overlay textures into ordered scene planes.
        return (
            self._make_ui_layer(scene, ui_shell, frame_index, camera_state),
            self._make_interaction_layer(scene, interaction_path, camera_state),
        )

    def _build_interaction_overlay(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
    ) -> Path:
        """Generate the cursor/brush overlay texture for one frame.

        The live camera and this frame's design planes ride along so the
        overlay projects its anchors through the SAME camera as the artwork
        (t_9f672973: the static screen mapping desynced cursor from pan).
        """
        interaction_context = InteractionFrameContext(
            output_size=scene.output_size,
            layer_images=scene.layer_images,
            manifest_layers=scene.manifest_layers,
            animator_layers=scene.animator_layers,
            texture_dir=scene.scene_tex_dir,
            scene_size=scene.canvas_size,
            scene_origin=scene.scene_origin,
            document_rect=scene.runtime_document_rect,
            screen_transform=scene.screen_transform,
            canvas_mapping=scene.mapping,
            camera_state=camera_state,
            frame_planes={layer.layer_id: layer for layer in frame_layers},
        )
        return self._interaction_ui.generate_interaction_ui(
            interaction_context, frame_index
        )

    def _make_ui_layer(
        self,
        scene: CompositedSceneVO,
        ui_shell: object,
        frame_index: int,
        camera_state: CameraState,
    ) -> SceneLayer:
        """Build the Photoshop UI shell plane with optional parallax and zoom factors."""
        base_scale = scene.mapping.output_plane_world_scale(
            camera_state, plane_z=31.0
        )
        cam_zoom_ratio = scene.camera_distance / max(1.0, camera_state.position.z)
        ui_zoom = 1.0 + (cam_zoom_ratio - 1.0) * UI_ZOOM_FACTOR
        scale = base_scale * UI_OVERSCAN_MARGIN * ui_zoom
        pos_x = camera_state.position.x * (1.0 - UI_PARALLAX_FACTOR)
        pos_y = camera_state.position.y * (1.0 - UI_PARALLAX_FACTOR)
        return SceneLayer(
            layer_id="photoshop-ui",
            name="Photoshop UI",
            kind=SceneLayerKind.UI,
            texture_path=str(scene.scene_tex_dir / f"ui-{frame_index:06d}.png"),
            image_data=ui_shell,
            transform=SceneTransform(
                position=Vector3(pos_x, pos_y, 31.0),
                scale=Scale3(scale, scale, 1.0),
            ),
            visible=True,
        )

    def _make_interaction_layer(
        self,
        scene: CompositedSceneVO,
        interaction_path: Path,
        camera_state: CameraState,
    ) -> SceneLayer:
        """Build the cursor and brush interaction overlay plane."""
        scale = scene.mapping.output_plane_world_scale(camera_state, plane_z=100.0)
        return SceneLayer(
            layer_id="interaction-overlay",
            name="Cursor and Brush UI",
            kind=SceneLayerKind.CURSOR,
            texture_path=str(interaction_path),
            image_data=peek_texture(str(interaction_path)),
            transform=SceneTransform(
                position=Vector3(
                    camera_state.position.x, camera_state.position.y, 100.0
                ),
                scale=Scale3(scale, scale, 1.0),
            ),
            visible=True,
        )

    @staticmethod
    def _scaled_plane_transform(
        transform: SceneTransform, scale: float
    ) -> SceneTransform:
        """Return the plane transform re-scaled uniformly on X/Y."""
        return SceneTransform(
            position=transform.position,
            rotation=transform.rotation,
            scale=Scale3(scale, scale, transform.scale.z),
        )


__all__ = ["CompositorDependencies", "CompositorOrchestrator"]
