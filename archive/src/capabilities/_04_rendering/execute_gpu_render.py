"""
Module: execute_gpu_render.py

Tujuan:
    Frame spec → GPU-rendered frame buffer

Masalah:
    GPU rendering needs shader compilation, texture upload, and framebuffer readback

Solusi:
    Executes single-frame GPU render with texture management and framebuffer readback
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    CompositeConfig,
    PipelineManager,
)
from src.core._02_capabilities._04_rendering._05_logic.gpu_render_utils import (
    execute_render_loop,
    setup_viewport_and_video,
)
from src.core._02_capabilities._04_rendering._07_services.ui_helper_module import (
    build_ui_layer_list,
)

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CameraEntity,
    CompositorPort,
    CursorOverlayPort,
    EngineState,
    GpuRendererPort,
    LayerCompositorPort,
    LayerEntity,
    RenderConfig,
    VideoPort,
    WorldEntity,
)

# Factory type aliases (blind)
AnimControllerFactory = Callable[[int, int], Any]
CompositorFactory = Callable[[Any, Any], Any]


def execute_gpu_render(  # noqa: PLR0913
    world: WorldEntity,
    config: RenderConfig,
    timeline: Any,  # TimelineEntity
    video_port: VideoPort,
    ui_renderer: Any,
    find_layer_fn: Callable[[str], LayerEntity | None],
    progress_callback: Callable[[EngineState, int, int, str], None],
    camera: CameraEntity,
    gpu_port: GpuRendererPort | None,
    backend: Any | None = None,
    compositor_port: CompositorPort | None = None,
    anim_controller_factory: AnimControllerFactory | None = None,
    compositor_factory: CompositorFactory | None = None,
    cursor_overlay_adapter: CursorOverlayPort | None = None,
    layer_compositor_adapter: LayerCompositorPort | None = None,
    media_output: Any | None = None,  # MediaOutputPath
) -> str:
    if not gpu_port:
        raise RuntimeError(
            "GPU Port not initialized on GPURenderStrategy (passed as None to execute)"
        )

    # Resolve Output Path
    final_output_path = config.output_path
    if media_output and hasattr(media_output, "final_video_path"):
        # Prefer managed path if available
        final_output_path = str(media_output.final_video_path)

    # 1. Setup Viewport & Video
    viewport = setup_viewport_and_video(config, video_port, final_output_path)

    # 2. Setup Animator & Init Layers
    if anim_controller_factory:
        anim_controller = anim_controller_factory(config.width, config.height)
    else:
        raise RuntimeError(
            "anim_controller_factory must be injected (Hexagonal Boundary)"
        )

    layer_ids = [layer.id for layer in world.scene.calculate_iterate_visible()]
    anim_controller.calculate_initialize_layers(layer_ids)

    # 3. Setup Compositor
    if compositor_factory:
        compositor = compositor_factory(world, viewport)
    else:
        raise RuntimeError("compositor_factory must be injected (Hexagonal Boundary)")

    total_frames = int(timeline.total_duration * config.fps)

    # 4. Render Static UI
    progress_callback(
        EngineState.RENDERING, 0, total_frames, "Rendering static UI (GPU)..."
    )

    layer_list = build_ui_layer_list(world)
    static_ui = ui_renderer.render_static_ui(layer_list)

    # 5. Setup Pipeline Manager with GPU Backend
    if not backend:
        print(
            "Warning: GPU Backend not injected, falling back to CPU logic in PipelineManager"
        )

    pipeline_cfg = CompositeConfig(
        width=config.width, height=config.height, fps=config.fps
    )
    pipeline = PipelineManager(pipeline_cfg, backend=backend)

    # 6. Execute Loop
    execute_render_loop(
        pipeline,
        static_ui,
        timeline,
        anim_controller,
        compositor,
        find_layer_fn,
        progress_callback,
        cursor_overlay_adapter,
        config,
        camera,
        video_port,
        total_frames,
    )

    progress_callback(EngineState.COMPLETE, total_frames, total_frames, "Complete!")
    return final_output_path
