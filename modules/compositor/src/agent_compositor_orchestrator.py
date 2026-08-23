"""Dependency-aware single-video agent for the six-capability compositor."""

import json
import math
import shutil
from collections.abc import Callable
from pathlib import Path
from threading import Lock

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.compositor.src.utility_frame_composer import (
    active_camera_layer_index,
    camera_target_for_layer,
)
from modules.compositor.src.utility_photoshop_ui import (
    photoshop_document_rect,
    photoshop_safe_area_geometry,
)
from modules.compositor.src.utility_technical_rendering import (
    store_texture,
)
from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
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
from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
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
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CAMERA_DAMPING_FACTOR,
    CAMERA_ZOOM_MAX,
    CAMERA_ZOOM_MIN,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasRect,
    PsdToMp4Result,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)


class CompositorOrchestrator(CompositorAggregate):
    """Run one PSD render sequentially from planning through encoding.

    This agent orchestrates the Scripting, Animator, and Compositor modules
    to produce the final video artifact.
    """

    def __init__(
        self,
        scripting: ScriptingAggregate,
        animator: AnimatorAggregate,
        canvas_mapping: CanvasMappingProtocol,
        interaction_ui: InteractionUIProtocol,
        photoshop_ui: PhotoshopUIProtocol,
        design_mockup: DesignMockupProtocol,
        camera_projection: CameraProjectionProtocol,
        technical_rendering: TechnicalRenderingProtocol,
        config: PsdToMp4Config | None = None,
        progress_callback: Callable[[PipelineProgress], None] | None = None,
    ) -> None:
        self._scripting = scripting
        self._animator = animator
        self._canvas_mapping = canvas_mapping
        self._interaction_ui = interaction_ui
        self._photoshop_ui = photoshop_ui
        self._design_mockup = design_mockup
        self._camera_projection = camera_projection
        self._scene_renderer = technical_rendering

        self._config = config or PsdToMp4Config()
        self._progress_callback = progress_callback
        self._stage = PipelineStage.IDLE
        self._progress = PipelineProgress(stage=PipelineStage.IDLE)
        self._cancel_requested = False

        self._run_lock = Lock()
        self._active = False

    @property
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        return self._active

    @property
    def stage(self) -> PipelineStage:
        """Return the current sequential pipeline stage."""
        return self._stage

    @property
    def progress(self) -> PipelineProgress:
        """Return the latest progress snapshot."""
        return self._progress

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback."""
        self._progress_callback = callback

    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        if self._stage in {
            PipelineStage.VALIDATING,
            PipelineStage.PLANNING,
            PipelineStage.ANIMATING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
        }:
            self._cancel_requested = True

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

    def render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        """Run one PSD through scripting, animator, compositor, and encoder."""
        self._acquire_run()
        try:
            return self._execute_render(psd_path, output_path, work_dir)
        finally:
            self._release_run()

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
        self._archive_manifests(
            source_path, scripting_manifest_path, animator_manifest_path
        )
        total_frames = int(animator_manifest["total_frames"])
        fps = float(animator_manifest["fps"])
        manifest_layers = scripting_manifest.get("layers")
        animator_layers = animator_manifest.get("layers")
        if not isinstance(manifest_layers, list) or not isinstance(
            animator_layers, dict
        ):
            raise TypeError("Pipeline manifests have incompatible layer structures")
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

    def _execute_render(
        self, psd_path: Path, output_path: Path, work_dir: Path
    ) -> PsdToMp4Result:
        active_stages = {
            PipelineStage.VALIDATING,
            PipelineStage.PLANNING,
            PipelineStage.ANIMATING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
        }
        if self._stage in active_stages:
            raise RuntimeError("A sequential render is already in progress")

        source_path = self._validate_psd_source(psd_path)
        self._cancel_requested = False
        encoder: TechnicalRenderingProtocol | None = None
        try:
            self._emit_progress(
                PipelineStage.VALIDATING, message="Validating PSD input"
            )
            work_dir.mkdir(parents=True, exist_ok=True)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._ensure_not_cancelled(None, output_path)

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
            manifest_layers = scripting_manifest["layers"]
            animator_layers = animator_manifest["layers"]
            psd = PSDImage.open(source_path)
            layer_images = self._load_root_layers(psd)
            canvas_size, scene_origin = self._design_mockup.infer_scene_space(
                layer_images
            )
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
            document_geometry = photoshop_safe_area_geometry(
                (self._config.width, self._config.height)
            )
            document_safe = document_geometry["document_safe"]
            document_viewport = document_geometry["document_viewport"]
            screen_transform = self._design_mockup.adaptive_safe_zone_transform(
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
                    float(document_viewport[0]),
                    float(document_viewport[1]),
                    float(document_viewport[2]),
                    float(document_viewport[3]),
                ),
            )
            camera_distance = self._camera_distance(
                canvas_size, (self._config.width, self._config.height)
            )
            neutral_camera = CameraState(
                position=Vector3(0.0, 0.0, camera_distance),
                target=Vector3(),
            )
            frame_mapping = self._canvas_mapping.build_canvas_mapping(
                (self._config.width, self._config.height),
                canvas_size,
                scene_origin,
                CanvasRect(*runtime_document_rect),
            )
            scene_fit_scale = self._camera_projection.scene_scale_for_safe_zone(
                screen_transform.pixels_per_scene,
                mapping.ui_scale,
                neutral_camera,
            )
            background_texture_path = (
                work_dir / "scene-textures" / "photoshop-workspace-background.png"
            )
            background_image = Image.new(
                "RGBA", (self._config.width, self._config.height), (38, 38, 38, 255)
            )
            store_texture(str(background_texture_path), background_image)
            canvas_texture_path = work_dir / "scene-textures" / "document-canvas.png"
            document_canvas = Image.new(
                "RGBA", (self._config.width, self._config.height), (0, 0, 0, 0)
            )
            document_canvas_draw = ImageDraw.Draw(document_canvas)
            document_canvas_draw.rectangle(
                runtime_document_rect,
                fill=(83, 83, 83, 255),
            )
            store_texture(str(canvas_texture_path), document_canvas)
            encoder = self._scene_renderer
            encoder.start_recording(
                str(output_path),
                (self._config.width, self._config.height),
                fps=int(fps),
                codec=self._config.codec,
                quality="medium",
                crf=self._config.crf,
                preset=self._config.preset,
                progress_callback=self._on_encoder_progress,
                target_frames=total_frames,
                aspect_ratio="9:16",
            )
            for frame_index in range(total_frames):
                self._ensure_not_cancelled(encoder, output_path)
                camera_state = self._camera_state_for_frame(
                    manifest_layers,
                    layer_images,
                    animator_layers,
                    frame_index,
                    canvas_size,
                    scene_origin,
                    scene_fit_scale,
                    camera_distance,
                )
                frame_layers = self._design_mockup.build_frame_layers(
                    base_layers=design_mockup_layers,
                    layer_images=layer_images,
                    manifest_layers=manifest_layers,
                    animator_layers=animator_layers,
                    frame_index=frame_index,
                    canvas_size=canvas_size,
                    texture_dir=work_dir / "scene-textures",
                    scene_origin=scene_origin,
                    screen_transform=screen_transform,
                    camera_state=camera_state,
                    output_size=(self._config.width, self._config.height),
                    document_rect=runtime_document_rect,
                    mapping=frame_mapping,
                )
                background_scale = (
                    self._camera_projection.plane_scale_for_full_frame(
                        (self._config.width, self._config.height),
                        camera_state,
                        plane_z=-200.0,
                    )
                )
                ui_scale = mapping.ui_scale
                canvas_scale = (
                    ui_scale * (camera_distance + 100.0) / (camera_distance - 31.0)
                )
                interaction_scale = ui_scale
                ui_path = work_dir / "scene-textures" / f"ui-{frame_index:06d}.png"
                ui_shell = self._photoshop_ui.render_frame(
                    manifest_layers,
                    layer_images,
                    frame_index,
                    (self._config.width, self._config.height),
                    CanvasRect(*runtime_document_rect),
                    total_frames,
                )
                store_texture(str(ui_path), ui_shell)
                interaction_path = self._interaction_ui.render_frame(
                    output_size=(self._config.width, self._config.height),
                    layer_images=layer_images,
                    manifest_layers=manifest_layers,
                    animator_layers=animator_layers,
                    frame_index=frame_index,
                    texture_dir=work_dir / "scene-textures",
                    scene_size=canvas_size,
                    scene_origin=scene_origin,
                    document_rect=runtime_document_rect,
                    screen_transform=screen_transform,
                )
                clip_bounds = mapping.clip_bounds_world()
                layers_tuple = (
                    SceneLayer(
                        layer_id="photoshop-workspace-background",
                        name="Photoshop Workspace Background",
                        kind=SceneLayerKind.CANVAS,
                        texture_path=str(background_texture_path),
                        image_data=background_image,
                        transform=SceneTransform(
                            position=Vector3(0.0, 0.0, -200.0),
                            scale=Scale3(background_scale, background_scale, 1.0),
                        ),
                        visible=True,
                    ),
                    SceneLayer(
                        layer_id="document-canvas",
                        name="Photoshop Document Canvas",
                        kind=SceneLayerKind.CANVAS,
                        texture_path=str(canvas_texture_path),
                        image_data=document_canvas,
                        transform=SceneTransform(
                            position=Vector3(0.0, 0.0, -100.0),
                            scale=Scale3(canvas_scale, canvas_scale, 1.0),
                        ),
                        visible=True,
                    ),
                    *frame_layers,
                    SceneLayer(
                        layer_id="photoshop-ui",
                        name="Photoshop UI",
                        kind=SceneLayerKind.UI,
                        texture_path=str(ui_path),
                        image_data=ui_shell,
                        transform=SceneTransform(
                            position=Vector3(0.0, 0.0, 31.0),
                            scale=Scale3(ui_scale, ui_scale, 1.0),
                        ),
                        visible=True,
                    ),
                    SceneLayer(
                        layer_id="interaction-overlay",
                        name="Cursor and Brush UI",
                        kind=SceneLayerKind.CURSOR,
                        texture_path=str(interaction_path),
                        transform=SceneTransform(
                            position=Vector3(0.0, 0.0, 100.0),
                            scale=Scale3(interaction_scale, interaction_scale, 1.0),
                        ),
                        visible=True,
                    ),
                )
                frame = self._scene_renderer.render(
                    SceneFrame(
                        layers=layers_tuple,
                        camera=camera_state,
                        output_size=(self._config.width, self._config.height),
                        frame_index=frame_index,
                        clip_bounds=clip_bounds,
                    )
                )
                encoder.add_frame(frame)
                self._emit_progress(
                    PipelineStage.ENCODING,
                    frame_index + 1,
                    total_frames,
                    "Encoding frame",
                )

            self._ensure_not_cancelled(encoder, output_path)
            encoder.save()
            if not output_path.is_file() or output_path.stat().st_size == 0:
                raise RuntimeError(
                    f"FFmpeg did not produce a non-empty video: {output_path}"
                )
            self._emit_progress(
                PipelineStage.COMPLETED,
                total_frames,
                total_frames,
                "Sequential render completed",
            )
            return PsdToMp4Result(
                video_path=output_path,
                scripting_manifest_path=scripting_manifest_path,
                animator_manifest_path=animator_manifest_path,
                total_frames=total_frames,
                fps=fps,
            )
        except PipelineCancelledError:
            raise
        except Exception as exc:
            if encoder is not None:
                encoder.cancel()
            shutil.rmtree(work_dir / "scene-textures", ignore_errors=True)
            self._emit_progress(PipelineStage.FAILED, message=str(exc))
            raise
        finally:
            shutil.rmtree(work_dir / "scene-textures", ignore_errors=True)

    @staticmethod
    def _camera_state_for_frame(
        manifest_layers: list[dict[str, object]],
        layer_images: dict[str, tuple[tuple[int, int, int, int], object]],
        animator_layers: dict[str, object],
        frame_index: int,
        scene_size: tuple[int, int],
        scene_origin: tuple[int, int],
        scene_scale: float,
        camera_distance: float,
    ) -> CameraState:
        active_index = active_camera_layer_index(
            manifest_layers, frame_index
        )
        if active_index is None:
            return CameraState(
                position=Vector3(0.0, 0.0, camera_distance), target=Vector3()
            )
        focus_x, focus_y, zoom = camera_target_for_layer(
            manifest_layers[active_index],
            layer_images,
            animator_layers,
            frame_index,
            scene_size,
        )
        raw_target = Vector3(
            (focus_x - scene_origin[0] - scene_size[0] / 2.0) * scene_scale,
            (scene_size[1] / 2.0 - (focus_y - scene_origin[1])) * scene_scale,
            0.0,
        )
        target = Vector3(
            raw_target.x * CAMERA_DAMPING_FACTOR,
            raw_target.y * CAMERA_DAMPING_FACTOR,
            0.0,
        )
        limited_zoom = min(max(zoom, CAMERA_ZOOM_MIN), CAMERA_ZOOM_MAX)
        return CameraState(
            position=Vector3(target.x, target.y, camera_distance / limited_zoom),
            target=target,
        )

    @staticmethod
    def _camera_distance(
        canvas_size: tuple[int, int], output_size: tuple[int, int]
    ) -> float:
        canvas_width, canvas_height = canvas_size
        output_width, output_height = output_size
        aspect = output_width / output_height
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * 52.0))
        visible_height = max(canvas_height, canvas_width / aspect)
        return visible_height / (2.0 * math.tan(field_of_view / 2.0)) * 1.1

    @staticmethod
    def _archive_manifests(
        source_path: Path,
        scripting_manifest_path: Path,
        animator_manifest_path: Path,
    ) -> None:
        """Copy run manifests into the per-PSD XDG manifest folder."""
        manifests_dir = (
            XDGPaths.psd_output_dir(source_path.stem) / "manifest"
        )
        manifests_dir.mkdir(parents=True, exist_ok=True)
        for source_name, archived_name in (
            (scripting_manifest_path, "scripting-manifest.json"),
            (animator_manifest_path, "animator-manifest.json"),
        ):
            shutil.copyfile(source_name, manifests_dir / archived_name)

    @staticmethod
    def _load_root_layers(
        psd: PSDImage,
    ) -> dict[str, tuple[tuple[int, int, int, int], object]]:
        result: dict[str, tuple[tuple[int, int, int, int], object]] = {}
        for layer in psd:
            image = layer.composite()
            if image is None:
                raise ValueError(f"PSD layer is empty: {layer.name!r}")
            bbox = layer.bbox
            if bbox is None:
                raise ValueError(f"PSD layer has no bounds: {layer.name!r}")
            name = str(layer.name).split("\x00", 1)[0]
            result[name] = (bbox, image.convert("RGBA"))
        return result


__all__ = ["CompositorOrchestrator"]
