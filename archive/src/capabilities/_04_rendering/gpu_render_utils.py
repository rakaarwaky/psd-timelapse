"""
Module: gpu_render_utils.py

Tujuan:
    GPU state → Utility functions for GPU operations

Masalah:
    GPU operations need helper utilities for texture management and shader compilation

Solusi:
    Provides GPU utility functions: texture creation, shader compilation, buffer management
"""

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    SpatialDimension,
)

from collections.abc import Callable
from typing import Any

from src.core._02_capabilities._04_rendering._04_pipelines.pipeline_manager_module import (
    PipelineManager,
)
from src.core._02_capabilities._04_rendering._07_services.cursor_overlay_module import (
    CursorOverlay,
)

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CameraEntity,
    EngineState,
    RenderConfig,
    VideoPort,
    ViewportEntity,
)

# Type aliases
ProgressCallback = Callable[[EngineState, int, int, str], None]


def setup_viewport_and_video(
    config: RenderConfig, video_port: VideoPort, output_path: str
) -> ViewportEntity:
    """Initialize viewport and start video recording."""
    viewport = ViewportEntity(
        id="gpu_vp",
        position=(0, 0),
        dimensions=SpatialDimension(
            width=config.width, height=config.height, depth=0, unit="px"
        ),
        zoom_level=1.0,
        coordinate_space="screen",
        constraints=[],
        children=[],
    )
    video_port.start_recording(output_path, viewport)
    return viewport


def execute_render_loop(  # noqa: PLR0913
    pipeline: PipelineManager,
    static_ui: Any,
    timeline: Any,
    anim_controller: Any,
    compositor: Any,
    find_layer_fn: Callable[..., Any],
    progress_callback: ProgressCallback,
    cursor_overlay: CursorOverlay,
    config: RenderConfig,
    camera: CameraEntity,
    video_port: VideoPort,
    total_frames: int,
) -> None:
    """Execute the core GPU render loop."""

    def _emit_progress_adapter(current: int, total: int) -> None:
        percent = int(current / total * 100) if total > 0 else 0
        progress_callback(
            EngineState.RENDERING,
            current,
            total,
            f"GPU Frame {current}/{total} ({percent}%)",
        )

    for frame_num, frame_data in pipeline.iterate_frames(
        static_ui=static_ui,
        timeline=timeline,
        anim_controller=anim_controller,
        compositor=compositor,
        find_layer_fn=find_layer_fn,
        progress_callback=_emit_progress_adapter,
        cursor_overlay=cursor_overlay,
    ):
        # Camera Update
        timestamp = frame_num / config.fps
        get_camera_fn = getattr(timeline, "get_camera_at", None)
        if get_camera_fn:
            cam_action = get_camera_fn(timestamp)
            if cam_action:
                t = (timestamp - cam_action.start_time) / cam_action.duration
                camera.lerp_to(cam_action.end_position, cam_action.end_zoom, t)

        # Add frame to video port - the adapter handles conversion if needed (GPU to CPU etc.)
        video_port.add_frame(frame_data)

    # Finalize
    progress_callback(EngineState.SAVING, total_frames, total_frames, "Saving video...")
    video_port.save()
