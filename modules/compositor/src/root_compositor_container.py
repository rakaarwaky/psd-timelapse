"""Dependency-injection container and root execution pipeline for the compositor module."""

import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.animator.src.root_animator_container import AnimatorContainer
from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator
from modules.compositor.src.capabilities_camera_projection import (
    CameraProjectionCapability,
)
from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping, CanvasRect
from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_frame_composer import FrameComposer
from modules.compositor.src.capabilities_interaction_ui import (
    SceneInteractionOverlayBuilder,
)
from modules.compositor.src.capabilities_photoshop_ui import (
    compose_photoshop_ui_frame,
    photoshop_document_rect,
    photoshop_safe_area_geometry,
    prepare_photoshop_ui_shell,
)
from modules.compositor.src.capabilities_technical_rendering import (
    FFmpegVideoAdapter,
    ModernGLSceneRenderer,
)
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.compositor import (
    CameraProjectionProtocol,
    CanvasMappingProtocol,
    DesignMockupProtocol,
    InteractionUIProtocol,
    PhotoshopUIProtocol,
    TechnicalRenderingProtocol,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)


def build_compositor_feature(
    video_port: FFmpegVideoAdapter | None = None,
) -> dict[str, object]:
    """Build one six-capability compositor graph for one video run."""
    video = video_port or FFmpegVideoAdapter()
    capabilities = {
        "canvas_mapping": CanvasMapping,
        "interaction_ui": SceneInteractionOverlayBuilder,
        "photoshop_ui": compose_photoshop_ui_frame,
        "design_mockup": DesignMockupBuilder,
        "camera_projection": CameraProjectionCapability,
        "technical_rendering": ModernGLSceneRenderer,
    }
    orchestrator = CompositorOrchestrator(video_port=video, capabilities=capabilities)
    return {"video": video, "capabilities": capabilities, "compositor_orchestrator": orchestrator}


class CompositorContainer:
    """Own the six capability bindings and one sequential orchestrator."""

    def __init__(self) -> None:
        self._video_port = FFmpegVideoAdapter()
        self._capabilities = {
            "canvas_mapping": CanvasMapping,
            "interaction_ui": SceneInteractionOverlayBuilder,
            "photoshop_ui": compose_photoshop_ui_frame,
            "design_mockup": DesignMockupBuilder,
            "camera_projection": CameraProjectionCapability,
            "technical_rendering": ModernGLSceneRenderer,
        }
        self._orchestrator = CompositorOrchestrator(
            video_port=self._video_port,
            capabilities=self._capabilities,
        )

    @property
    def orchestrator(self) -> CompositorOrchestrator:
        """Return the single agent orchestrator."""
        return self._orchestrator

    @property
    def video_port(self) -> FFmpegVideoAdapter:
        """Return the sequential FFmpeg adapter."""
        return self._video_port

    @property
    def capabilities(self) -> dict[str, object]:
        """Return the six capability bindings."""
        return dict(self._capabilities)


@dataclass(frozen=True)
class PsdToMp4Config:
    """Canonical P0 render settings."""

    width: int = 1080
    height: int = 1920
    crf: int = 18
    preset: str = "veryfast"
    codec: str = "libx264"


@dataclass(frozen=True)
class PsdToMp4Result:
    """Artifacts emitted by the end-to-end pipeline."""

    video_path: Path
    scripting_manifest_path: Path
    animator_manifest_path: Path
    total_frames: int
    fps: float


class PsdToMp4Pipeline:
    """Run one PSD render sequentially from planning through encoding."""

    def __init__(
        self,
        scripting: ScriptingContainer | None = None,
        animator: AnimatorContainer | None = None,
        frame_composer: type[FrameComposer] | None = None,
        scene_renderer: ModernGLSceneRenderer | None = None,
        config: PsdToMp4Config | None = None,
        progress_callback: Callable[[PipelineProgress], None] | None = None,
    ) -> None:
        self._scripting = scripting or ScriptingContainer()
        self._animator = animator or AnimatorContainer()
        self._frame_composer = frame_composer or FrameComposer
        self._scene_renderer = scene_renderer or ModernGLSceneRenderer()
        self._camera_projection = CameraProjectionCapability()
        self._config = config or PsdToMp4Config()
        self._progress_callback = progress_callback
        self._stage = PipelineStage.IDLE
        self._progress = PipelineProgress(stage=PipelineStage.IDLE)
        self._cancel_requested = False

    @property
    def stage(self) -> PipelineStage:
        """Return the current sequential pipeline stage."""
        return self._stage

    @property
    def progress(self) -> PipelineProgress:
        """Return the latest progress snapshot."""
        return self._progress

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
        self, encoder: FFmpegVideoAdapter | None, output_path: Path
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

    def render(self, psd_path: Path, output_path: Path, work_dir: Path) -> PsdToMp4Result:
        """Run one PSD through scripting, animator, compositor, and encoder."""
        active_stages = {
            PipelineStage.VALIDATING,
            PipelineStage.PLANNING,
            PipelineStage.ANIMATING,
            PipelineStage.COMPOSITING,
            PipelineStage.ENCODING,
        }
        if self._stage in active_stages:
            raise RuntimeError("A sequential render is already in progress")

        source_path = psd_path.expanduser().resolve()
        if not source_path.is_file():
            raise FileNotFoundError(f"PSD input not found: {source_path}")
        if source_path.suffix.lower() not in {".psd", ".psb", ".pdd"}:
            raise ValueError(f"Unsupported PSD extension: {source_path.suffix}")

        self._cancel_requested = False
        encoder: FFmpegVideoAdapter | None = None
        try:
            self._emit_progress(PipelineStage.VALIDATING, message="Validating PSD input")
            work_dir.mkdir(parents=True, exist_ok=True)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._ensure_not_cancelled(None, output_path)

            scripting_manifest_path = work_dir / f"scripting-manifest-{source_path.stem}.json"
            animator_manifest_path = work_dir / f"animator-manifest-{source_path.stem}.json"

            self._emit_progress(PipelineStage.PLANNING, message="Building scripting manifest")
            self._scripting.orchestrator.orchestrate(
                PsdFilePathVO(value=str(source_path)),
                output_path=ManifestPathVO(value=str(scripting_manifest_path)),
            )
            self._ensure_not_cancelled(None, output_path)

            self._emit_progress(PipelineStage.ANIMATING, message="Building animator manifest")
            self._animator.orchestrator.orchestrate(
                search_dir=FilePath(value=str(scripting_manifest_path)),
                output_path=FilePath(value=str(animator_manifest_path)),
                psd_path=str(source_path),
            )
            self._ensure_not_cancelled(None, output_path)

            animator_manifest = json.loads(animator_manifest_path.read_text(encoding="utf-8"))
            scripting_manifest = json.loads(scripting_manifest_path.read_text(encoding="utf-8"))
            total_frames = int(animator_manifest["total_frames"])
            fps = float(animator_manifest["fps"])
            manifest_layers = scripting_manifest.get("layers")
            animator_layers = animator_manifest.get("layers")
            if not isinstance(manifest_layers, list) or not isinstance(animator_layers, dict):
                raise ValueError("Pipeline manifests have incompatible layer structures")
            if total_frames <= 0 or fps <= 0:
                raise ValueError("Animator manifest must contain positive frame count and FPS")

            self._emit_progress(
                PipelineStage.COMPOSITING,
                total=total_frames,
                message="Compositing sequential frames",
            )
            psd = PSDImage.open(source_path)
            layer_images = self._load_root_layers(psd)
            canvas_size, scene_origin = DesignMockupBuilder.infer_scene_space(layer_images)
            design_mockup_layers = DesignMockupBuilder.map_layers(
                layer_images,
                manifest_layers,
                canvas_size,
                work_dir / "scene-textures",
                scene_origin,
            )
            runtime_document_rect = photoshop_document_rect((self._config.width, self._config.height))
            mapping = CanvasMapping.from_scene_bounds(
                (self._config.width, self._config.height),
                canvas_size,
                scene_origin,
                document_rect=CanvasRect(*runtime_document_rect),
            )
            document_geometry = photoshop_safe_area_geometry((self._config.width, self._config.height))
            screen_transform = DesignMockupBuilder.adaptive_safe_zone_transform(
                (self._config.width, self._config.height),
                runtime_document_rect,
                layer_images,
                manifest_layers,
                tuple(float(value) for value in document_geometry["document_safe"]),
                tuple(float(value) for value in document_geometry["document_viewport"]),
            )
            camera_distance = self._camera_distance(canvas_size, (self._config.width, self._config.height))
            neutral_camera = CameraState(
                position=Vector3(0.0, 0.0, camera_distance),
                target=Vector3(),
            )
            scene_fit_scale = self._camera_projection.scene_scale_for_safe_zone(
                screen_transform.pixels_per_scene,
                mapping.ui_scale,
                neutral_camera,
            )
            background_texture_path = work_dir / "scene-textures" / "photoshop-workspace-background.png"
            Image.new("RGBA", (self._config.width, self._config.height), (38, 38, 38, 255)).save(background_texture_path)
            canvas_texture_path = work_dir / "scene-textures" / "document-canvas.png"
            document_canvas = Image.new("RGBA", (self._config.width, self._config.height), (0, 0, 0, 0))
            document_canvas_draw = ImageDraw.Draw(document_canvas)
            document_canvas_draw.rectangle(
                runtime_document_rect,
                fill=(83, 83, 83, 255),
            )
            canvas_texture_path.parent.mkdir(parents=True, exist_ok=True)
            document_canvas.save(canvas_texture_path)
            encoder = FFmpegVideoAdapter()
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
                if self._scene_renderer is not None:
                    frame_layers = DesignMockupBuilder.map_frame_with_reveals(
                        design_mockup_layers,
                        layer_images,
                        manifest_layers,
                        animator_layers,
                        frame_index,
                        canvas_size,
                        work_dir / "scene-textures",
                        scene_origin,
                    )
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
                    design_scene_scale = self._camera_projection.scene_scale_for_safe_zone(
                        screen_transform.pixels_per_scene,
                        mapping.ui_scale,
                        camera_state,
                    )
                    frame_layers = DesignMockupBuilder.scale_design_mockup_layers(frame_layers, design_scene_scale)
                    anchors_by_z = {
                        layer.transform.position.z: self._camera_projection.world_anchor_for_output_point(
                            (self._config.width, self._config.height),
                            screen_transform.target_center,
                            camera_state,
                            layer.transform.position.z,
                        )
                        for layer in frame_layers
                    }
                    frame_layers = DesignMockupBuilder.anchor_layers(frame_layers, anchors_by_z)
                    background_scale = self._camera_projection.plane_scale_for_full_frame(
                        (self._config.width, self._config.height), camera_state, plane_z=-200.0
                    )
                    ui_scale = mapping.ui_scale
                    canvas_scale = ui_scale * (camera_distance + 100.0) / (camera_distance - 31.0)
                    interaction_scale = ui_scale
                    ui_path = work_dir / "scene-textures" / f"ui-{frame_index:06d}.png"
                    ui_shell = prepare_photoshop_ui_shell(
                        manifest_layers,
                        layer_images,
                        frame_index,
                        (self._config.width, self._config.height),
                        runtime_document_rect,
                        total_frames,
                    )
                    ui_shell.save(ui_path)
                    interaction_path = SceneInteractionOverlayBuilder.write_overlay(
                        (self._config.width, self._config.height),
                        runtime_document_rect,
                        canvas_size,
                        scene_origin,
                        layer_images,
                        manifest_layers,
                        animator_layers,
                        frame_index,
                        work_dir / "scene-textures",
                        screen_transform=screen_transform,
                    )
                    clip_bounds = mapping.clip_bounds_world()
                    frame_layers = (
                        SceneLayer(
                            layer_id="photoshop-workspace-background",
                            name="Photoshop Workspace Background",
                            kind=SceneLayerKind.CANVAS,
                            texture_path=str(background_texture_path),
                            transform=SceneTransform(position=Vector3(0.0, 0.0, -200.0), scale=Scale3(background_scale, background_scale, 1.0)),
                            visible=True,
                        ),
                        SceneLayer(
                            layer_id="document-canvas",
                            name="Photoshop Document Canvas",
                            kind=SceneLayerKind.CANVAS,
                            texture_path=str(canvas_texture_path),
                            transform=SceneTransform(position=Vector3(0.0, 0.0, -100.0), scale=Scale3(canvas_scale, canvas_scale, 1.0)),
                            visible=True,
                        ),
                        *frame_layers,
                        SceneLayer(
                            layer_id="photoshop-ui",
                            name="Photoshop UI",
                            kind=SceneLayerKind.UI,
                            texture_path=str(ui_path),
                            transform=SceneTransform(position=Vector3(0.0, 0.0, 31.0), scale=Scale3(ui_scale, ui_scale, 1.0)),
                            visible=True,
                        ),
                        SceneLayer(
                            layer_id="interaction-overlay",
                            name="Cursor and Brush UI",
                            kind=SceneLayerKind.CURSOR,
                            texture_path=str(interaction_path),
                            transform=SceneTransform(position=Vector3(0.0, 0.0, 100.0), scale=Scale3(interaction_scale, interaction_scale, 1.0)),
                            visible=True,
                        ),
                    )
                    frame = self._scene_renderer.render(
                        SceneFrame(
                            layers=frame_layers,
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
                    continue
                composed = self._frame_composer.compose_manifest_frame(
                    layer_images,
                    manifest_layers,
                    animator_layers,
                    frame_index,
                    canvas_size,
                )
                prepared = self._frame_composer.prepare_canvas(
                    composed, (self._config.width, self._config.height)
                )
                scene = self._frame_composer.compose_photoshop_ui(
                    prepared,
                    (self._config.width, self._config.height),
                    layers=manifest_layers,
                    layer_images=layer_images,
                    frame_index=frame_index,
                )
                frame = self._frame_composer.apply_camera_motion(
                    scene,
                    frame_index,
                    total_frames,
                    (self._config.width, self._config.height),
                    manifest_layers=manifest_layers,
                    layer_images=layer_images,
                    animator_layers=animator_layers,
                    scene_canvas_size=canvas_size,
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
                raise RuntimeError(f"FFmpeg did not produce a non-empty video: {output_path}")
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
            self._emit_progress(PipelineStage.FAILED, message=str(exc))
            raise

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
        active_index = FrameComposer._active_camera_layer_index(manifest_layers, frame_index)
        if active_index is None:
            return CameraState(position=Vector3(0.0, 0.0, camera_distance), target=Vector3())
        focus_x, focus_y, zoom = FrameComposer._camera_target_for_layer(
            manifest_layers[active_index], layer_images, animator_layers, frame_index, scene_size
        )
        raw_target = Vector3(
            (focus_x - scene_origin[0] - scene_size[0] / 2.0) * scene_scale,
            (scene_size[1] / 2.0 - (focus_y - scene_origin[1])) * scene_scale,
            0.0,
        )
        target = Vector3(raw_target.x * 0.05, raw_target.y * 0.05, 0.0)
        limited_zoom = min(max(zoom, 1.0), 1.03)
        return CameraState(
            position=Vector3(target.x, target.y, camera_distance / limited_zoom),
            target=target,
        )

    @staticmethod
    def _camera_distance(canvas_size: tuple[int, int], output_size: tuple[int, int]) -> float:
        """Choose a perspective distance that contains the complete PSD canvas."""
        canvas_width, canvas_height = canvas_size
        output_width, output_height = output_size
        aspect = output_width / output_height
        field_of_view = 2.0 * math.atan(36.0 / (2.0 * 52.0))
        visible_height = max(canvas_height, canvas_width / aspect)
        return visible_height / (2.0 * math.tan(field_of_view / 2.0)) * 1.1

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
