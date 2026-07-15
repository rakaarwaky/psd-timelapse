"""
Purpose: Frame data → Rendered output using various strategies.
"""

from collections.abc import Callable
from dataclasses import dataclass

from modules.shared.src.animator.taxonomy_animator_domain_vo import ViewportEntity
from modules.shared.src.common.contract_adapter_port import CompositorPort, GpuRendererPort
from modules.shared.src.common.taxonomy_common_vo import EngineState, SpatialDimension
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
from modules.shared.src.compositor.taxonomy_compositor_ui_entity import CursorOverlay
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS, DEFAULT_WIDTH, DEFAULT_HEIGHT  # noqa: F401 — AES202 mandatory
from modules.shared.src.compositor.contract_rendering_protocol import RendererProtocol  # noqa: F401 — AES202 mandatory

try:
    from modules.shared.src.scripting.taxonomy_scripting_config_vo import RenderContext
except ImportError:
    RenderContext = object


@dataclass
class CompositeConfig:
    """Configuration for composite rendering."""

    width: int = 1920
    height: int = 1080
    fps: int = 30

# Factory type aliases (blind)
AnimControllerFactory = Callable[[int, int], object]
CompositorFactory = Callable[[object, object], object]


# ── CPU Render Strategy ──────────────────────────────────────────────


class CPURenderStrategy:
    def __init__(self, world: WorldEntity):
        self.world = world

    def execute(
        self,
        context: RenderContext,
        anim_controller_factory: AnimControllerFactory | None = None,
        compositor_factory: CompositorFactory | None = None,
        execution_fn: Callable | None = None,
        backend: object | None = None,
        cursor_overlay_adapter: object | None = None,
        layer_compositor_adapter: object | None = None,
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


# ── GPU Render Strategy ──────────────────────────────────────────────


class GPURenderStrategy:
    def __init__(self, world: WorldEntity):
        self.world = world
        self.gpu_port: GpuRendererPort | None = None
        self.ui_renderer_factory: Callable[[], object] | None = None
        self.compositor_port: CompositorPort | None = None
        self.backend: object = None

    def initialize(
        self,
        gpu_port: GpuRendererPort,
        ui_renderer_factory: Callable[[], object],
        compositor: CompositorPort | None = None,
        backend: object = None,
        cursor_overlay_adapter: object = None,
        layer_compositor_adapter: object = None,
    ) -> None:
        self.gpu_port = gpu_port
        self.ui_renderer_factory = ui_renderer_factory
        self.compositor_port = compositor
        self.backend = backend
        self.cursor_overlay_adapter = cursor_overlay_adapter
        self.layer_compositor_adapter = layer_compositor_adapter

    def execute(
        self,
        context: RenderContext,
        anim_controller_factory: AnimControllerFactory | None = None,
        compositor_factory: CompositorFactory | None = None,
        execution_fn: Callable | None = None,
        **kwargs: object,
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


# ── Optimized Render Strategy ────────────────────────────────────────


class OptimizedRenderStrategy:
    def __init__(self, world: WorldEntity):
        self.world = world

    def execute(
        self, context: RenderContext, **kwargs: object
    ) -> str:
        config = context.config
        timeline = context.timeline
        video_port = context.video_port
        ui_renderer = context.ui_renderer
        _find_layer = context.find_layer_fn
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
        _compositor = context.compositor_factory(self.world, viewport)
        total_frames = int(timeline.total_duration * config.fps)
        progress_callback(EngineState.RENDERING, 0, total_frames, "Rendering static UI...")
        layer_list = []
        if hasattr(self.world, "scene"):
            for layer in self.world.scene.calculate_iterate_visible():
                layer_list.append({
                    "name": getattr(layer, "name", ""),
                    "visible": getattr(layer, "visible", True),
                    "locked": getattr(layer, "name", "").lower() == "background",
                })
        static_ui = ui_renderer.render_static_ui(layer_list)
        _pipeline_cfg = CompositeConfig(
            width=config.width, height=config.height, fps=config.fps
        )
        # Get backend from context or kwargs (dependency injection)
        backend = kwargs.get("backend") or getattr(context, "backend", None)
        if backend is None:
            raise ValueError("backend must be injected via DI — no default fallback")
        _cursor_overlay = CursorOverlay(size=32)

        def _emit_progress_adapter(current, total) -> None:
            progress_callback(
                EngineState.RENDERING, current, total, f"Frame {current}/{total}"
            )

        # Use a simple render loop fallback when PipelineManager is unavailable
        for frame_num in range(total_frames):
            if hasattr(video_port, "add_frame"):
                video_port.add_frame(static_ui)
            _emit_progress_adapter(frame_num + 1, total_frames)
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
        progress_callback(EngineState.SAVING, total_frames, total_frames, "Saving video")
        output_path = video_port.save()
        progress_callback(EngineState.COMPLETE, total_frames, total_frames, "Complete!")
        return output_path
