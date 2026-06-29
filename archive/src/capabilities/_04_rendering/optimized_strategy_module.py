"""
Module: optimized_strategy_module.py

Tujuan:
    Frame data → Optimally rendered output using best available path

Masalah:
    Need to maximize performance by using GPU when available and CPU as fallback

Solusi:
    Hybrid strategy that profiles frame complexity, uses GPU for heavy frames and CPU for light ones
"""

from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any

# Pipeline dependencies
from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    CompositeConfig,
    PipelineManager,
)
from src.core._02_capabilities._04_rendering._07_services.cursor_overlay_module import (
    CursorOverlay,
)
from src.core._02_capabilities._04_rendering._07_services.ui_helper_module import (
    build_ui_layer_list,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    EngineState,
    RenderContext,
    SpatialDimension,
    ViewportEntity,
    WorldEntity,
)
from src.infrastructure._03_external._01_render.Adapter_Pillow_Backend import (
    CpuBackendAdapter,
)

if TYPE_CHECKING:
    pass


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
        backend = CpuBackendAdapter()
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
