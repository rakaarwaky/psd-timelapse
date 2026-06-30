"""
Module: render_pipeline_module.py

Tujuan:
    Config → Configured render pipeline instance

Masalah:
    Pipeline needs initialization with correct configuration and port wiring

Solusi:
    Module that creates and configures the render pipeline from config and ports
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

import gc
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

# from src.core._02_capabilities._02_animator import AnimationController
# from src.core._02_capabilities._03_compositor import FrameCompositor
from src.core._02_capabilities._04_rendering._04_pipelines.progress_emitter import (
    ProgressEmitter,
)
from src.core._02_capabilities._04_rendering._04_pipelines.render_loop_runner import (
    RenderLoopRunner,
)

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CameraEntity,
    DomainEvent,
    LoggerPort,
    MediaOutputPath,
    NotificationPort,
    NullLogger,
    NullNotifier,
    PipelineConfig,
    PipelineState,
    ProgressCallback,
    SpatialDimension,
    TimelineEntity,
    TimePort,
    Vector2D,
    VideoPort,
    ViewportEntity,
    WorldEntity,
    WorldId,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        CompositorProtocol as FrameCompositor,
    )


def _RenderPipeline____init__(
    self,
    world: WorldEntity,
    timeline: TimelineEntity,
    video_port: VideoPort,
    config: PipelineConfig,
    logger: LoggerPort | None = None,
    notifier: NotificationPort | None = None,
    time_port: TimePort | None = None,
    media_output: MediaOutputPath | None = None,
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
    self._emitter = ProgressEmitter(self.notifier)
    self.animator_factory = None
    self.compositor_factory = None


def _RenderPipeline__wire(
    self, animator_factory: Callable, compositor_factory: Callable
) -> None:
    """Inject factories."""
    self.animator_factory = animator_factory
    self.compositor_factory = compositor_factory


def _RenderPipeline__set_progress_callback(self, callback: ProgressCallback) -> None:
    self._emitter.set_callback(callback)


def _RenderPipeline__cancel(self) -> None:
    self._cancelled = True
    if self.state == PipelineState.RENDERING:
        self.video_port.cancel()


def _RenderPipeline__state(self) -> PipelineState:
    return self._emitter.current_state


def _RenderPipeline__run(self) -> str:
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
        runner = RenderLoopRunner(
            config=self.config,
            video_port=self.video_port,
            camera=self.camera,
            emitter=self._emitter,
            get_elapsed=lambda start: self._get_elapsed(start),
            check_cancelled=lambda: self._cancelled,
        )
        completed = runner.run(
            self.timeline, controller, compositor, total_frames, start_time
        )
        if not completed:
            return ""
        return self._finalize_pipeline(compositor, total_frames, start_time)
    except Exception as e:
        self._handle_error(e)
        raise


def _RenderPipeline__get_estimated_duration(self) -> float:
    """Estimate total render time based on complexity."""
    frame_count = int(self.timeline.total_duration * self.config.fps)
    return frame_count * 0.1


def _RenderPipeline___get_time(self) -> float:
    return self.time_port.now() if self.time_port else time.time()


def _RenderPipeline___get_elapsed(self, start_time: float) -> float:
    if self.time_port:
        return self.time_port.elapsed_since(start_time)
    return time.time() - start_time


def _RenderPipeline___start_pipeline(self, start_time: float) -> None:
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
    self._emitter.emit(PipelineState.PREPARING, 0, 1, "Initializing")
    self.video_port.start_recording(output_path, self.viewport, self.config.codec)


def _RenderPipeline___finalize_pipeline(
    self, compositor: FrameCompositor, total_frames: int, start_time: float
) -> str:
    self._emitter.emit(
        PipelineState.ENCODING, total_frames, total_frames, "Encoding video"
    )
    output_path = self.video_port.save()
    compositor.clear_cache()
    gc.collect()
    elapsed = self._get_elapsed(start_time)
    self._emitter.emit(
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


def _RenderPipeline___handle_error(self, e: Exception) -> None:
    self.logger.error(f"Render failed: {e!s}", exception=e)
    self.notifier.publish(
        DomainEvent.ERROR_OCCURRED, {"error": str(e), "phase": self.state.value}
    )
    self._emitter.emit(PipelineState.ERROR, 0, 0, str(e))


def RenderPipeline(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderPipeline`."""
    _obj = SimpleNamespace(_capability_name="RenderPipeline")
    setattr(_obj, "wire", MethodType(_RenderPipeline__wire, _obj))
    setattr(
        _obj,
        "set_progress_callback",
        MethodType(_RenderPipeline__set_progress_callback, _obj),
    )
    setattr(_obj, "cancel", MethodType(_RenderPipeline__cancel, _obj))
    setattr(_obj, "run", MethodType(_RenderPipeline__run, _obj))
    setattr(
        _obj,
        "get_estimated_duration",
        MethodType(_RenderPipeline__get_estimated_duration, _obj),
    )
    setattr(_obj, "_get_time", MethodType(_RenderPipeline___get_time, _obj))
    setattr(_obj, "_get_elapsed", MethodType(_RenderPipeline___get_elapsed, _obj))
    setattr(_obj, "_start_pipeline", MethodType(_RenderPipeline___start_pipeline, _obj))
    setattr(
        _obj,
        "_finalize_pipeline",
        MethodType(_RenderPipeline___finalize_pipeline, _obj),
    )
    setattr(_obj, "_handle_error", MethodType(_RenderPipeline___handle_error, _obj))
    _RenderPipeline____init__(_obj, *args, **kwargs)
    setattr(_obj, "state", _RenderPipeline__state(_obj))
    return _obj
