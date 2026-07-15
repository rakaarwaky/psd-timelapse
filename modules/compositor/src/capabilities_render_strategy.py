"""
Module: render_strategy_module.py

Tujuan:
    Frame data → Rendered output using various strategies

Masalah:
    Different rendering scenarios require different strategies (CPU, GPU, optimized)

Solusi:
    Unified render strategy module with CPU, GPU, and optimized strategies
"""

from __future__ import annotations

from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any

from ..contract_rendering_protocol import (
    CompositorPort,
    EngineState,
    GpuRendererPort,
    RenderContext,
    SpatialDimension,
    ViewportEntity,
    WorldEntity,
)

# Factory type aliases (blind)
AnimControllerFactory = Callable[[int, int], Any]
CompositorFactory = Callable[[Any, Any], Any]

if TYPE_CHECKING:
    pass


# ── CPU Render Strategy ──────────────────────────────────────────────


def _CPURenderStrategy____init__(self, world: WorldEntity):
    self.world = world


def _CPURenderStrategy__execute(
    self,
    context: RenderContext,
    anim_controller_factory: AnimControllerFactory | None = None,
    compositor_factory: CompositorFactory | None = None,
    execution_fn: Callable | None = None,
    backend: Any | None = None,
    cursor_overlay_adapter: Any | None = None,
    layer_compositor_adapter: Any | None = None,
) -> str:
    # Setup pipeline with backend from kwargs
    if backend is None:
        raise ValueError("backend must be injected via DI — no default fallback")
    # The following line seems to be incomplete or malformed in the instruction.
    # Assuming `pipeline_cfg` is defined elsewhere or this is a placeholder.
    # Also, removing the trailing single quote from the instruction.
    # pipeline = PipelineManager(pipeline_cfg, backend=backend)
    if execution_fn is None:
        raise RuntimeError(
            "execution_fn must be injected into CPURenderStrategy (Hexagonal Boundary)"
        )
    return execution_fn(
        world=self.world,
        config=context.config,
        timeline=context.timeline,
        video_port=context.video_port,
        ui_renderer=context.ui_renderer,
        find_layer_fn=context.find_layer_fn,
        progress_callback=context.emit_fn,
        camera=context.camera,
        media_output=context.media_output,
        anim_controller_factory=anim_controller_factory,
        compositor_factory=compositor_factory,
        backend=backend,
        cursor_overlay_adapter=cursor_overlay_adapter,
        layer_compositor_adapter=layer_compositor_adapter,
    )


def CPURenderStrategy(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CPURenderStrategy`."""
    _obj = SimpleNamespace(_capability_name="CPURenderStrategy")
    setattr(_obj, "execute", MethodType(_CPURenderStrategy__execute, _obj))
    _CPURenderStrategy____init__(_obj, *args, **kwargs)
    return _obj


# ── GPU Render Strategy ──────────────────────────────────────────────


def _GPURenderStrategy____init__(self, world: WorldEntity):
    self.world = world
    self.gpu_port: GpuRendererPort | None = None
    self.ui_renderer_factory: Callable[[], Any] | None = None
    self.compositor_port: CompositorPort | None = None
    self.backend: Any = None


def _GPURenderStrategy__initialize(
    self,
    gpu_port: GpuRendererPort,
    ui_renderer_factory: Callable[[], Any],
    compositor: CompositorPort | None = None,
    backend: Any = None,
    cursor_overlay_adapter: Any = None,
    layer_compositor_adapter: Any = None,
) -> None:
    self.gpu_port = gpu_port
    self.ui_renderer_factory = ui_renderer_factory
    self.compositor_port = compositor
    self.backend = backend
    self.cursor_overlay_adapter = cursor_overlay_adapter
    self.layer_compositor_adapter = layer_compositor_adapter


def _GPURenderStrategy__execute(
    self,
    context: RenderContext,
    anim_controller_factory: AnimControllerFactory | None = None,
    compositor_factory: CompositorFactory | None = None,
    execution_fn: Callable | None = None,
    **kwargs: Any,
) -> str:
    if execution_fn is None:
        raise RuntimeError(
            "execution_fn must be injected into GPURenderStrategy (Hexagonal Boundary)"
        )

    backend_to_use = self.backend
    if backend_to_use is None:
        raise ValueError("backend must be injected via DI — no default fallback")

    return execution_fn(
        world=self.world,
        config=context.config,
        timeline=context.timeline,
        video_port=context.video_port,
        ui_renderer=context.ui_renderer,
        find_layer_fn=context.find_layer_fn,
        progress_callback=context.emit_fn,
        camera=context.camera,
        gpu_port=self.gpu_port,
        backend=backend_to_use,
        compositor_port=self.compositor_port,
        anim_controller_factory=anim_controller_factory,
        compositor_factory=compositor_factory,
        cursor_overlay_adapter=self.cursor_overlay_adapter,
        layer_compositor_adapter=self.layer_compositor_adapter,
        media_output=context.media_output,
    )


def GPURenderStrategy(*args, **kwargs):
    """Factory compatibility wrapper replacing class `GPURenderStrategy`."""
    _obj = SimpleNamespace(_capability_name="GPURenderStrategy")
    setattr(_obj, "initialize", MethodType(_GPURenderStrategy__initialize, _obj))
    setattr(_obj, "execute", MethodType(_GPURenderStrategy__execute, _obj))
    _GPURenderStrategy____init__(_obj, *args, **kwargs)
    return _obj


# ── Optimized Render Strategy ────────────────────────────────────────


def _OptimizedRenderStrategy____init__(self, world: WorldEntity):
    self.world = world


def _OptimizedRenderStrategy__execute(
    self, context: RenderContext, **kwargs: Any
) -> str:
    config = context.config
    timeline = context.timeline
    video_port = context.video_port
    ui_renderer = context.ui_renderer
    find_layer = context.find_layer_fn
    progress_callback = context.emit_fn
    camera = context.camera
    media_output = context.media_output
    viewport = ViewportEntity(
        id="opt_render_vp",
        position=(0, 0),
        dimensions=SpatialDimension(
            width=config.width, height=config.height, depth=0, unit="px"
        ),
        zoom_level=1.0,
        coordinate_space="screen",
        constraints=[],
        children=[],
    )
    output_path = (
        str(media_output.final_video_path) if media_output else config.output_path
    )
    video_port.start_recording(output_path, viewport)
    if not context.animator_factory:
        raise RuntimeError("Animator Factory missing")
    anim_controller = context.animator_factory(config.width, config.height)
    layer_ids = [layer.id for layer in self.world.scene.calculate_iterate_visible()]
    anim_controller.calculate_initialize_layers(layer_ids)
    if not context.compositor_factory:
        raise RuntimeError("Compositor Factory missing")
    compositor = context.compositor_factory(self.world, viewport)
    total_frames = int(timeline.total_duration * config.fps)
    progress_callback(EngineState.RENDERING, 0, total_frames, "Rendering static UI...")
    layer_list = build_ui_layer_list(self.world)
    static_ui = ui_renderer.render_static_ui(layer_list)
    pipeline_cfg = CompositeConfig(
        width=config.width, height=config.height, fps=config.fps
    )
    # Get backend from context or kwargs (dependency injection)
    backend = kwargs.get("backend") or getattr(context, "backend", None)
    if backend is None:
        raise ValueError("backend must be injected via DI — no default fallback")
    pipeline = PipelineManager(pipeline_cfg, backend=backend)
    cursor_overlay = CursorOverlay(size=32)

    def _emit_progress_adapter(current, total) -> None:
        progress_callback(
            EngineState.RENDERING, current, total, f"Frame {current}/{total}"
        )

    for frame_num, frame in pipeline.iterate_frames(
        static_ui=static_ui,
        timeline=timeline,
        anim_controller=anim_controller,
        compositor=compositor,
        find_layer_fn=find_layer,
        progress_callback=_emit_progress_adapter,
        cursor_overlay=cursor_overlay,
    ):
        timestamp = frame_num / config.fps
        get_camera_fn = getattr(timeline, "get_camera_at", None)
        cam_action = get_camera_fn(timestamp) if get_camera_fn else None
        if cam_action:
            duration = getattr(cam_action, "duration", 0.0) or 0.0
            if duration > 0:
                t = (timestamp - cam_action.start_time) / duration
            else:
                t = 1.0
            if (
                hasattr(camera, "lerp_to")
                and hasattr(cam_action, "end_position")
                and hasattr(cam_action, "end_zoom")
            ):
                camera.lerp_to(cam_action.end_position, cam_action.end_zoom, t)
        video_port.add_frame(frame)
    progress_callback(EngineState.SAVING, total_frames, total_frames, "Saving video")
    output_path = video_port.save()
    progress_callback(EngineState.COMPLETE, total_frames, total_frames, "Complete!")
    return output_path


def OptimizedRenderStrategy(*args, **kwargs):
    """Factory compatibility wrapper replacing class `OptimizedRenderStrategy`."""
    _obj = SimpleNamespace(_capability_name="OptimizedRenderStrategy")
    setattr(_obj, "execute", MethodType(_OptimizedRenderStrategy__execute, _obj))
    _OptimizedRenderStrategy____init__(_obj, *args, **kwargs)
    return _obj
