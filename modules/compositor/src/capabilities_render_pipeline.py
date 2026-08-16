"""
Purpose: Config → Configured render pipeline instance with progress tracking.
"""

import gc
import time
from collections.abc import Callable

from modules.shared.src.animator.taxonomy_animator_camera_entity import CameraEntity
from modules.shared.src.animator.taxonomy_animator_domain_vo import TimelineEntity, LayerEntity
from modules.shared.src.animator.taxonomy_animator_camera_vo import Vector2D
from modules.shared.src.common.contract_adapter_protocol import (
    LoggerPort, NotificationPort, TimePort, VideoPort,
)
from modules.shared.src.common.taxonomy_common_vo import (
    DomainEvent, NullLogger, NullNotifier, RenderConfig, SpatialDimension, WorldId,
)
from modules.shared.src.scripting.taxonomy_scripting_world_entity import ViewportEntity, WorldEntity
from modules.shared.src.compositor.taxonomy_compositor_constant import MIN_CONTENT_SCALE, MAX_CONTENT_SCALE
from modules.shared.src.compositor.contract_render_pipeline_protocol import RenderPipelineProtocol

# Types that may not exist in shared — use object as fallback
try:
    from modules.shared.src.scripting.taxonomy_scripting_config_vo import PipelineConfig, PipelineProgress, PipelineState, ProgressCallback, RenderContext
except ImportError:
    PipelineConfig = object
    PipelineProgress = object
    PipelineState = object
    ProgressCallback = object
    RenderContext = object

try:
    from modules.shared.src.scripting.taxonomy_scripting_config_vo import MediaOutputPath
except ImportError:
    MediaOutputPath = object


class RenderPipeline(RenderPipelineProtocol):

    # ==========================================
    # [Public] Core Pipeline Lifecycle
    # ==========================================

    # [Public]
    def __init__(
        self,
        world: WorldEntity,
        timeline: TimelineEntity,
        video_port: VideoPort,
        config: PipelineConfig,
        logger: LoggerPort | None = None,
        notifier: NotificationPort | None = None,
        time_port: TimePort | None = None,
        media_output: MediaOutputPath | None = None,
        ui_renderer_factory: Callable[[], object] | None = None,
        backend: object | None = None,
        callback: ProgressCallback | None = None,
    ):
        self.world = world
        self.timeline = timeline
        self.video_port = video_port
        self.config = config
        self.logger = logger or NullLogger()
        self.notifier = notifier or NullNotifier()
        self.time_port = time_port
        self.media_output = media_output
        self.viewport = ViewportEntity(
            id="pipeline_vp",
            position=(0, 0),
            dimensions=SpatialDimension(
                width=config.width, height=config.height, depth=0, unit="px"
            ),
            zoom_level=1.0,
            coordinate_space="screen",
            constraints=[],
            children=[],
        )
        self.camera = CameraEntity(
            world_id=WorldId("default_world"),
            position=Vector2D(x=float(config.width / 2), y=float(config.height / 2)),
            zoom_level=1.0,
            viewport=SpatialDimension(
                width=config.width, height=config.height, depth=0, unit="px"
            ),
        )
        self._cancelled = False
        self.animator_factory = None
        self.compositor_factory = None

        # ProgressEmitter fields
        self._callback = callback
        self._state = PipelineState.IDLE

        # RenderContextFactory fields
        self._ui_renderer_factory = ui_renderer_factory

        # PipelineManager fields
        self.backend = backend

    # [Public]
    def set_callback(self, callback: ProgressCallback) -> None:
        self._callback = callback

    # [Public]
    @property
    def current_state(self) -> PipelineState:
        return self._state

    # [Public]
    def create_render_context(self, config: RenderConfig) -> RenderContext:
        if not all([self.timeline, self.video_port, self._ui_renderer_factory]):
            raise RuntimeError("Components missing")
        if self._ui_renderer_factory is None:
            raise RuntimeError("UI Renderer Factory is missing")
        return RenderContext(
            config=config,
            timeline=self.timeline,
            video_port=self.video_port,
            ui_renderer=self._ui_renderer_factory(),
            find_layer_fn=self._find_layer,
            emit_fn=self._emit,
            camera=self.camera,
            media_output=self.media_output,
            animator_factory=self.animator_factory,
            compositor_factory=self.compositor_factory,
        )

    # [Public]
    def wire(
        self, animator_factory: Callable, compositor_factory: Callable
    ) -> None:
        """Inject factories."""
        self.animator_factory = animator_factory
        self.compositor_factory = compositor_factory

    # [Public]
    def set_progress_callback(self, callback: ProgressCallback) -> None:
        self._callback = callback

    # [Public]
    def cancel(self) -> None:
        self._cancelled = True
        if self.state == PipelineState.RENDERING:
            self.video_port.cancel()

    # [Public]
    @property
    def state(self) -> PipelineState:
        return self._state

    # [Public]
    def run(self) -> str:
        """Execute the full render pipeline."""
        start_time = self._get_time()
        if not self.animator_factory or not self.compositor_factory:
            raise RuntimeError(
                "Factories must be wired into RenderPipeline (Hexagonal Boundary)"
            )
        try:
            self._start_pipeline(start_time)
            controller = self.animator_factory(
                self.viewport.output_width, self.viewport.output_height
            )
            if hasattr(controller, "initialize_layers"):
                layer_ids = [
                    layer.id for layer in self.world.scene.calculate_iterate_visible()
                ]
                controller.initialize_layers(layer_ids)
            compositor = self.compositor_factory(self.world, self.viewport)
            total_frames = int(self.timeline.total_duration * self.config.fps)
            # Inline render loop (RenderLoopRunner was removed as bloat)
            completed = True
            for frame_idx in range(total_frames):
                if self._cancelled:
                    completed = False
                    break
                controller.update(frame_idx / max(self.config.fps, 1))
                compositor.compose(self.world, self.camera, controller)
                self.video_port.add_frame(compositor.get_frame())
                self._emit(frame_idx, total_frames, self._get_elapsed(start_time))
            if not completed:
                return ""
            return self._finalize_pipeline(compositor, total_frames, start_time)
        except Exception as e:
            self._handle_error(e)
            raise

    # [Public]
    def get_estimated_duration(self) -> float:
        """Estimate total render time based on complexity."""
        frame_count = int(self.timeline.total_duration * self.config.fps)
        return frame_count * 0.1

    # [Public]
    def compose_frame(self, static_ui: object, psd_content: object) -> object:
        backend = self.backend
        frame = backend.copy(static_ui)
        if frame is None:
            frame = backend.create_blank(self.config.width, self.config.height)
        cw, ch = backend.get_size(psd_content)
        nw, nh, ix, iy = RenderPipeline.compute_content_layout(self.config, (int(cw), int(ch)))
        resized = backend.resize(psd_content, (nw, nh))
        backend.paste(frame, resized, (ix, iy))
        return frame

    # ==========================================
    # [Helper] Pipeline Progress & Verification
    # ==========================================

    # [Helper]
    def _emit(
        self,
        state: PipelineState,
        current: int,
        total: int,
        message: str,
        elapsed: float = 0,
        remaining: float = 0,
    ) -> None:
        self._state = state
        progress_data = {
            "state": state.value,
            "current_frame": current,
            "total_frames": total,
            "message": message,
            "elapsed_seconds": elapsed,
            "estimated_remaining": remaining,
            "percent": current / total * 100 if total > 0 else 0,
        }
        self.notifier.publish(DomainEvent.RENDER_PROGRESS, progress_data)
        if self._callback:
            self._callback(
                PipelineProgress(
                    state=state,
                    current_frame=current,
                    total_frames=total,
                    current_phase=state.value,
                    message=message,
                    elapsed_seconds=elapsed,
                    estimated_remaining=remaining,
                )
            )

    # [Helper]
    def _find_layer(self, layer_id: str) -> LayerEntity | None:
        if not self.world:
            return None
        for layer in self.world.scene.calculate_iterate_visible():
            if layer.id == layer_id:
                return layer
        return None

    # [Helper]
    def _get_time(self) -> float:
        return self.time_port.now() if self.time_port else time.time()

    # [Helper]
    def _get_elapsed(self, start_time: float) -> float:
        if self.time_port:
            return self.time_port.elapsed_since(start_time)
        return time.time() - start_time

    # [Helper]
    def _start_pipeline(self, start_time: float) -> None:
        self.logger.info("Starting render pipeline")
        output_path = (
            str(self.media_output.final_video_path)
            if self.media_output
            else self.config.output_path
        )
        self.notifier.publish(
            DomainEvent.RENDER_STARTED,
            {
                "output_path": output_path,
                "fps": self.config.fps,
                "resolution": f"{self.config.width}x{self.config.height}",
            },
        )
        self._emit(PipelineState.PREPARING, 0, 1, "Initializing")
        self.video_port.start_recording(
            output_path,
            self.viewport,
            fps=int(getattr(self.config, "fps", 30)),
            codec=str(getattr(self.config, "codec", "libx264")),
            quality=str(getattr(self.config, "quality", "high")),
            crf=int(getattr(self.config, "crf", 18)),
        )

    # [Helper]
    def _finalize_pipeline(
        self, compositor: object, total_frames: int, start_time: float
    ) -> str:
        self._emit(
            PipelineState.ENCODING, total_frames, total_frames, "Encoding video"
        )
        output_path = self.video_port.save()
        compositor.clear_cache()
        gc.collect()
        elapsed = self._get_elapsed(start_time)
        self._emit(
            PipelineState.COMPLETE,
            total_frames,
            total_frames,
            f"Complete in {elapsed:.1f}s",
            elapsed,
            0,
        )
        self.logger.info(f"Render complete: {output_path}")
        self.notifier.publish(
            DomainEvent.RENDER_COMPLETED,
            {
                "output_path": output_path,
                "total_frames": total_frames,
                "elapsed_seconds": elapsed,
            },
        )
        return output_path

    # [Helper]
    def _handle_error(self, e: Exception) -> None:
        self.logger.error(f"Render failed: {e!s}", exception=e)
        self.notifier.publish(
            DomainEvent.ERROR_OCCURRED, {"error": str(e), "phase": self.state.value}
        )
        self._emit(PipelineState.ERROR, 0, 0, str(e))

    # ==========================================
    # [Utility] Layout Math Helpers
    # ==========================================

    # [Utility]
    @staticmethod
    def compute_content_layout(cfg: object, content_size: tuple[int, int]) -> tuple[int, int, int, int]:
        cw, ch = content_size
        if cw <= 0 or ch <= 0:
            return 1, 1, getattr(cfg, "canvas_left", 0), getattr(cfg, "canvas_top", 0)
        safe_scale = max(MIN_CONTENT_SCALE, min(MAX_CONTENT_SCALE, getattr(cfg, "content_scale", 1.0)))
        raw_scale = min(cfg.canvas_width / cw, cfg.canvas_height / ch)
        scale = max(MIN_CONTENT_SCALE, raw_scale * safe_scale)
        nw = max(1, min(int(round(cw * scale)), cfg.canvas_width))
        nh = max(1, min(int(round(ch * scale)), cfg.canvas_height))
        ix = getattr(cfg, "canvas_left", 0) + (cfg.canvas_width - nw) // 2
        iy = getattr(cfg, "canvas_top", 0) + (cfg.canvas_height - nh) // 2
        return nw, nh, ix, iy
