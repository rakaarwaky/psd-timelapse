"""Dependency-aware single-video agent for the six-capability compositor."""

import json
import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import TypedDict

from PIL import Image

from modules.compositor.src.utility_frame_composer import (
    archive_run_manifests,
    compute_frame_camera_state,
    load_psd_root_layers,
)
from modules.compositor.src.utility_photoshop_ui import (
    photoshop_document_rect,
)
from modules.compositor.src.utility_technical_rendering import (
    store_texture,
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
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
)
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    CanvasRect,
    InteractionFrameContext,
    PsdToMp4Result,
    RecordingParams,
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


class _SceneLayout(TypedDict):
    """Resolved scene geometry, mappings, and plane set for one run."""

    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    canvas_size: tuple[int, int]
    scene_origin: tuple[int, int]
    design_mockup_layers: Sequence[SceneLayer]
    runtime_document_rect: tuple[int, int, int, int]
    mapping: CanvasMapping
    frame_mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform


@dataclass(frozen=True)
class _RenderManifests:
    """Bundled manifest paths, payloads, and timing for one render session."""

    scripting_manifest_path: Path
    animator_manifest_path: Path
    scripting_manifest: dict
    animator_manifest: dict
    total_frames: int
    fps: float


@dataclass(frozen=True)
class _RenderTextures:
    """Persisted static textures for background and document canvas."""

    background_texture_path: Path
    background_image: Image.Image
    canvas_texture_path: Path
    document_canvas: Image.Image


@dataclass(frozen=True)
class _RenderSessionContext:
    """Run-static assets, geometry, and metrics for one render pipeline."""

    source_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float
    output_dims: tuple[int, int]
    scene_tex_dir: Path
    manifest_layers: list[dict]
    animator_layers: dict
    layer_images: dict[str, tuple[tuple[int, int, int, int], object]]
    canvas_size: tuple[int, int]
    scene_origin: tuple[int, int]
    design_mockup_layers: Sequence[SceneLayer]
    runtime_document_rect: tuple[int, int, int, int]
    doc_canvas_rect: CanvasRect
    frame_mapping: CanvasMapping
    screen_transform: ScreenSpaceTransform
    camera_distance: float
    scene_fit_scale: float
    ui_scale: float
    canvas_scale: float
    clip_bounds: tuple[float, float, float, float] | None
    background_texture_path: Path
    background_image: Image.Image
    canvas_texture_path: Path
    document_canvas: Image.Image
    interaction_scale: float


class CompositorOrchestrator(CompositorAggregate):
    """Run one PSD render sequentially from planning through encoding.

    This agent orchestrates the Scripting, Animator, and Compositor modules
    to produce the final video artifact.
    """

    # ─── Block 1: Class Definition & Constructor ──────────────
    def __init__(self, dependencies: CompositorDependencies) -> None:
        self._scripting = dependencies.scripting
        self._animator = dependencies.animator
        self._canvas_mapping = dependencies.canvas_mapping
        self._interaction_ui = dependencies.interaction_ui
        self._photoshop_ui = dependencies.photoshop_ui
        self._design_mockup = dependencies.design_mockup
        self._camera_projection = dependencies.camera_projection
        self._scene_renderer = dependencies.technical_rendering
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
        # Step 1: Read the reservation flag under the run lock.
        with self._run_lock:
            return self._active

    @property
    def stage(self) -> PipelineStage:
        """Return the current pipeline stage."""
        # Step 2: Read the current stage under the run lock.
        with self._run_lock:
            return self._stage

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register the progress callback for pipeline stage events."""
        # Step 3: Store the callback for later progress emission.
        self._progress_callback = callback

    def cancel(self) -> None:
        """Signal that the active render must stop at the next safe boundary."""
        # Step 4: Raise the cancel flag observed at every safe boundary.
        self._cancel_requested = True
        # Step 5: Broadcast the cancellation request to all listeners.
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Cancel requested by caller",
        )

    def render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        """Run one PSD through scripting, animator, compositor, and encoder."""
        # Step 6: Reserve this agent exclusively for the new video.
        self._acquire_run()
        try:
            # Step 7: Execute the full sequential render pipeline.
            return self._execute_render(psd_path, output_path, work_dir)
        finally:
            # Step 8: Release the reservation after success or failure.
            self._release_run()

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return f"CompositorOrchestrator(active={self._active}, stage={self._stage.value})"

    def _acquire_run(self) -> None:
        """Atomically reserve the agent for one video."""
        with self._run_lock:
            if self._active:
                raise RuntimeError("A compositor pipeline already processes one video")
            self._active = True

    def _release_run(self) -> None:
        """Release the single-video reservation after success or failure."""
        with self._run_lock:
            self._active = False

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

    def _ensure_not_cancelled(
        self, encoder: TechnicalRenderingProtocol | None, output_path: Path
    ) -> None:
        if not self._cancel_requested:
            return
        if encoder is not None:
            encoder.cancel()
        output_path.unlink(missing_ok=True)
        self._emit_progress(
            PipelineStage.CANCELLED,
            message="Sequential render cancelled by the caller",
        )
        raise PipelineCancelledError("Sequential render cancelled")

    def _on_encoder_progress(self, info: object) -> None:
        """Adapt FFmpeg progress into the shared sequential progress value."""
        if not isinstance(info, dict):
            return
        raw_current = info.get("frame_count", 0)
        raw_total = info.get("target_frames", self._progress.total)
        current = int(raw_current) if isinstance(raw_current, (int, float)) else 0
        total = int(raw_total) if isinstance(raw_total, (int, float)) else 0
        status = str(info.get("status", "encoding"))
        self._emit_progress(PipelineStage.ENCODING, current, total, status)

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

    def _generate_manifests(
        self, source_path: Path, work_dir: Path, output_path: Path
    ) -> tuple[Path, Path, dict, dict, int, float]:
        """Plan scripting/animator manifests and load their layer payloads."""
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
        self._ensure_not_cancelled(None, output_path)

        self._emit_progress(
            PipelineStage.ANIMATING, message="Building animator manifest"
        )
        self._animator.orchestrate(
            manifest_path=FilePath(value=str(scripting_manifest_path)),
            output_path=FilePath(value=str(animator_manifest_path)),
            psd_path=FilePath(value=str(source_path)),
        )
        self._ensure_not_cancelled(None, output_path)

        (
            scripting_manifest,
            animator_manifest,
        ) = self._parse_generated_manifests(scripting_manifest_path, animator_manifest_path)
        archive_run_manifests(
            source_path, scripting_manifest_path, animator_manifest_path
        )
        total_frames = int(animator_manifest["total_frames"])
        fps = float(animator_manifest["fps"])
        if total_frames <= 0 or fps <= 0:
            raise ValueError(
                "Animator manifest must contain positive frame count and FPS"
            )
        return (
            scripting_manifest_path,
            animator_manifest_path,
            scripting_manifest,
            animator_manifest,
            total_frames,
            fps,
        )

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
        if not isinstance(manifest_layers, list) or not isinstance(animator_layers, dict):
            raise TypeError("Pipeline manifests have incompatible layer structures")
        return scripting_manifest, animator_manifest

    def _execute_render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        """Run the full sequential render pipeline for one PSD source."""
        self._guard_idle_stage()
        source_path = self._validate_psd_source(psd_path)
        output_path = output_path.expanduser().resolve()
        work_dir = work_dir.expanduser().resolve()
        self._prepare_render_workspace(output_path, work_dir)

        encoder: TechnicalRenderingProtocol | None = None
        try:
            session = self._build_render_session(source_path, work_dir, output_path)
            encoder = self._scene_renderer
            encoder.start_recording(self._recording_request(session, str(output_path)))
            self._render_frame_loop(session, encoder, output_path)
            self._finalize_recording(encoder, output_path)
            self._emit_progress(
                PipelineStage.COMPLETED,
                session.total_frames,
                session.total_frames,
                "Sequential render completed",
            )
            return PsdToMp4Result(
                video_path=output_path,
                scripting_manifest_path=session.scripting_manifest_path,
                animator_manifest_path=session.animator_manifest_path,
                total_frames=session.total_frames,
                fps=session.fps,
            )
        except PipelineCancelledError:
            raise
        except Exception as exc:
            self._fail_render(encoder, work_dir, exc)
            raise
        finally:
            shutil.rmtree(work_dir / "scene-textures", ignore_errors=True)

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

    def _prepare_render_workspace(self, output_path: Path, work_dir: Path) -> None:
        """Create working directories and reset per-run pipeline state."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        work_dir.mkdir(parents=True, exist_ok=True)
        (work_dir / "scene-textures").mkdir(parents=True, exist_ok=True)
        self._cancel_requested = False
        self._emit_progress(PipelineStage.VALIDATING, message="Validating PSD input")
        self._ensure_not_cancelled(None, output_path)

    def _build_render_session(
        self, source_path: Path, work_dir: Path, output_path: Path
    ) -> _RenderSessionContext:
        """Assemble every run-static asset and metric into one context."""
        (
            scripting_manifest_path,
            animator_manifest_path,
            scripting_manifest,
            animator_manifest,
            total_frames,
            fps,
        ) = self._generate_manifests(source_path, work_dir, output_path)

        self._emit_progress(
            PipelineStage.COMPOSITING,
            total=total_frames,
            message="Compositing sequential frames",
        )
        layout = self._build_scene_layout(
            source_path, work_dir, scripting_manifest["layers"]
        )
        manifests = _RenderManifests(
            scripting_manifest_path=scripting_manifest_path,
            animator_manifest_path=animator_manifest_path,
            scripting_manifest=scripting_manifest,
            animator_manifest=animator_manifest,
            total_frames=total_frames,
            fps=fps,
        )
        base_textures = self._store_base_textures(work_dir)
        textures = _RenderTextures(
            background_texture_path=base_textures.background_texture_path,
            background_image=base_textures.background_image,
            canvas_texture_path=base_textures.canvas_texture_path,
            document_canvas=base_textures.document_canvas,
        )
        return self._assemble_render_session(
            source_path,
            work_dir,
            manifests,
            layout,
            textures,
        )

    def _assemble_render_session(
        self,
        source_path: Path,
        work_dir: Path,
        manifests: _RenderManifests,
        layout: _SceneLayout,
        textures: _RenderTextures,
    ) -> _RenderSessionContext:
        """Build the render session context from prepared assets."""
        mapping = layout["frame_mapping"]
        ui_scale = mapping.ui_scale
        camera_distance = 1500.0
        return _RenderSessionContext(
            source_path=source_path,
            scripting_manifest_path=manifests.scripting_manifest_path,
            animator_manifest_path=manifests.animator_manifest_path,
            total_frames=manifests.total_frames,
            fps=manifests.fps,
            output_dims=(self._config.width, self._config.height),
            scene_tex_dir=work_dir / "scene-textures",
            manifest_layers=manifests.scripting_manifest["layers"],
            animator_layers=manifests.animator_manifest["layers"],
            layer_images=layout["layer_images"],
            canvas_size=layout["canvas_size"],
            scene_origin=layout["scene_origin"],
            design_mockup_layers=layout["design_mockup_layers"],
            runtime_document_rect=layout["runtime_document_rect"],
            doc_canvas_rect=CanvasRect(*layout["runtime_document_rect"]),
            frame_mapping=mapping,
            screen_transform=layout["screen_transform"],
            camera_distance=camera_distance,
            scene_fit_scale=layout["frame_mapping"].scene_fit_scale,
            ui_scale=ui_scale,
            canvas_scale=ui_scale * (camera_distance + 100.0) / (camera_distance - 31.0),
            interaction_scale=ui_scale,
            clip_bounds=mapping.clip_bounds_world(),
            background_texture_path=textures.background_texture_path,
            background_image=textures.background_image,
            canvas_texture_path=textures.canvas_texture_path,
            document_canvas=textures.document_canvas,
        )

    def _build_scene_layout(
        self,
        source_path: Path,
        work_dir: Path,
        manifest_layers: list[dict],
    ) -> _SceneLayout:
        """Resolve scene geometry, mappings, planes, and safe-zone transform."""
        layer_images = load_psd_root_layers(source_path)
        canvas_size, scene_origin = self._design_mockup.infer_scene_space(layer_images)
        design_mockup_layers = self._design_mockup.map_layers(
            layer_images,
            manifest_layers,
            canvas_size,
            work_dir / "scene-textures",
            scene_origin,
        )
        runtime_document_rect = photoshop_document_rect(
            (self._config.width, self._config.height)
        )
        mapping = self._canvas_mapping.build_canvas_mapping(
            (self._config.width, self._config.height),
            canvas_size,
            scene_origin,
            document_rect=CanvasRect(*runtime_document_rect),
        )
        screen_transform = self._compute_safe_zone_transform(
            runtime_document_rect, layer_images, manifest_layers
        )
        frame_mapping = self._canvas_mapping.build_canvas_mapping(
            (self._config.width, self._config.height),
            canvas_size,
            scene_origin,
            document_rect=CanvasRect(*runtime_document_rect),
        )
        return _SceneLayout(
            layer_images=layer_images,
            canvas_size=canvas_size,
            scene_origin=scene_origin,
            design_mockup_layers=design_mockup_layers,
            runtime_document_rect=runtime_document_rect,
            mapping=mapping,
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
            runtime_document_rect[0] + 12,
            runtime_document_rect[1] + 12,
            runtime_document_rect[2] - 12,
            runtime_document_rect[3] - 12,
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

    def _store_base_textures(
        self, work_dir: Path
    ) -> _RenderTextures:
        """Persist static background and document-canvas textures."""
        background_image = Image.new(
            "RGBA",
            (self._config.width, self._config.height),
            (38, 38, 38, 255),
        )
        background_texture_path = (
            work_dir / "scene-textures" / "photoshop-background.png"
        )
        store_texture(str(background_texture_path), background_image)
        document_canvas = Image.new(
            "RGBA",
            (self._config.width, self._config.height),
            (83, 83, 83, 255),
        )
        canvas_texture_path = (
            work_dir / "scene-textures" / "photoshop-canvas.png"
        )
        store_texture(str(canvas_texture_path), document_canvas)
        return _RenderTextures(
            background_texture_path=background_texture_path,
            background_image=background_image,
            canvas_texture_path=canvas_texture_path,
            document_canvas=document_canvas,
        )

    def _recording_request(
        self, session: _RenderSessionContext, output_path: str
    ) -> RecordingParams:
        """Bundle encoder options for one sequential recording session."""
        return RecordingParams(
            output_path=output_path,
            size=session.output_dims,
            fps=int(session.fps),
            codec=self._config.codec,
            quality="medium",
            crf=self._config.crf,
            preset=self._config.preset,
            progress_callback=self._on_encoder_progress,
            target_frames=session.total_frames,
            aspect_ratio="9:16",
        )

    def _render_frame_loop(
        self,
        session: _RenderSessionContext,
        encoder: TechnicalRenderingProtocol,
        output_path: Path,
    ) -> None:
        """Render, encode, and report progress for every sequential frame."""
        for frame_index in range(session.total_frames):
            self._ensure_not_cancelled(encoder, output_path)
            frame = self._render_single_frame(session, frame_index)
            encoder.add_frame(frame)
            if (frame_index + 1) % 10 == 0 or frame_index + 1 == session.total_frames:
                self._emit_progress(
                    PipelineStage.ENCODING,
                    frame_index + 1,
                    session.total_frames,
                    "Encoding frame",
                )

    def _render_single_frame(
        self, session: _RenderSessionContext, frame_index: int
    ) -> object:
        """Compute camera, generate mockup, and render one frame."""
        camera_state = compute_frame_camera_state(
            session.manifest_layers,
            session.layer_images,
            session.animator_layers,
            frame_index,
            session.canvas_size,
            session.scene_origin,
            session.scene_fit_scale,
            session.camera_distance,
        )
        frame_layers = self._design_mockup.generate_design_mockup(
            DesignMockupFrameRequest(
                base_layers=session.design_mockup_layers,
                layer_images=session.layer_images,
                manifest_layers=session.manifest_layers,
                animator_layers=session.animator_layers,
                frame_index=frame_index,
                canvas_size=session.canvas_size,
                texture_dir=session.scene_tex_dir,
                scene_origin=session.scene_origin,
                screen_transform=session.screen_transform,
                camera_state=camera_state,
                output_size=session.output_dims,
                mapping=session.frame_mapping,
            )
        )
        return self._scene_renderer.render(
            SceneFrame(
                layers=self._frame_layer_stack(
                    session, camera_state, frame_layers, frame_index
                ),
                camera=camera_state,
                output_size=session.output_dims,
                frame_index=frame_index,
                clip_bounds=session.clip_bounds,
            )
        )

    def _frame_layer_stack(
        self,
        session: _RenderSessionContext,
        camera_state: CameraState,
        frame_layers: Sequence[SceneLayer],
        frame_index: int,
    ) -> tuple[SceneLayer, ...]:
        """Compose the ordered plane stack for one rendered frame."""
        background_scale = self._camera_projection.plane_scale_for_full_frame(
            session.output_dims,
            camera_state,
            plane_z=-200.0,
        )
        ui_shell = self._photoshop_ui.generate_photoshop_ui(
            session.manifest_layers,
            session.layer_images,
            frame_index,
            session.output_dims,
            session.doc_canvas_rect,
            session.total_frames,
        )
        interaction_path = self._build_interaction_overlay(session, frame_index)
        return (
            self._make_background_layer(session, background_scale),
            self._make_canvas_layer(session),
            *frame_layers,
            self._make_ui_layer(session, ui_shell, frame_index),
            self._make_interaction_layer(session, interaction_path),
        )

    def _build_interaction_overlay(
        self, session: _RenderSessionContext, frame_index: int
    ) -> Path:
        """Generate the cursor/brush overlay texture for one frame."""
        interaction_context = InteractionFrameContext(
            output_size=session.output_dims,
            layer_images=session.layer_images,
            manifest_layers=session.manifest_layers,
            animator_layers=session.animator_layers,
            texture_dir=session.scene_tex_dir,
            scene_size=session.canvas_size,
            scene_origin=session.scene_origin,
            document_rect=session.runtime_document_rect,
            screen_transform=session.screen_transform,
        )
        return self._interaction_ui.generate_interaction_ui(
            interaction_context, frame_index
        )

    def _make_background_layer(
        self, session: _RenderSessionContext, background_scale: float
    ) -> SceneLayer:
        """Build the Photoshop workspace background plane."""
        return SceneLayer(
            layer_id="photoshop-workspace-background",
            name="Photoshop Workspace Background",
            kind=SceneLayerKind.CANVAS,
            texture_path=str(session.background_texture_path),
            image_data=session.background_image,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, -200.0),
                scale=Scale3(background_scale, background_scale, 1.0),
            ),
            visible=True,
        )

    def _make_canvas_layer(self, session: _RenderSessionContext) -> SceneLayer:
        """Build the Photoshop document canvas plane."""
        return SceneLayer(
            layer_id="document-canvas",
            name="Photoshop Document Canvas",
            kind=SceneLayerKind.CANVAS,
            texture_path=str(session.canvas_texture_path),
            image_data=session.document_canvas,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, -100.0),
                scale=Scale3(session.canvas_scale, session.canvas_scale, 1.0),
            ),
            visible=True,
        )

    def _make_ui_layer(
        self, session: _RenderSessionContext, ui_shell: object, frame_index: int
    ) -> SceneLayer:
        """Build the Photoshop UI shell plane."""
        return SceneLayer(
            layer_id="photoshop-ui",
            name="Photoshop UI",
            kind=SceneLayerKind.UI,
            texture_path=str(session.scene_tex_dir / f"ui-{frame_index:06d}.png"),
            image_data=ui_shell,
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, 31.0),
                scale=Scale3(session.ui_scale, session.ui_scale, 1.0),
            ),
            visible=True,
        )

    def _make_interaction_layer(
        self, session: _RenderSessionContext, interaction_path: Path
    ) -> SceneLayer:
        """Build the cursor and brush interaction overlay plane."""
        return SceneLayer(
            layer_id="interaction-overlay",
            name="Cursor and Brush UI",
            kind=SceneLayerKind.CURSOR,
            texture_path=str(interaction_path),
            transform=SceneTransform(
                position=Vector3(0.0, 0.0, 100.0),
                scale=Scale3(session.interaction_scale, session.interaction_scale, 1.0),
            ),
            visible=True,
        )

    def _finalize_recording(
        self, encoder: TechnicalRenderingProtocol, output_path: Path
    ) -> None:
        """Seal the encoding and verify FFmpeg produced a non-empty video."""
        self._ensure_not_cancelled(encoder, output_path)
        encoder.save()
        if not output_path.is_file() or output_path.stat().st_size == 0:
            raise RuntimeError(
                f"FFmpeg did not produce a non-empty video: {output_path}"
            )

    def _fail_render(
        self,
        encoder: TechnicalRenderingProtocol | None,
        work_dir: Path,
        exc: Exception,
    ) -> None:
        """Cancel any active encoder and report the pipeline failure."""
        if encoder is not None:
            encoder.cancel()
        shutil.rmtree(work_dir / "scene-textures", ignore_errors=True)
        self._emit_progress(PipelineStage.FAILED, message=str(exc))



__all__ = ["CompositorOrchestrator"]
