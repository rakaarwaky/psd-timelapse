"""
Module: execute_cpu_render.py

Tujuan:
    Frame spec → CPU-rendered frame buffer

Masalah:
    CPU rendering of a single frame needs to apply compositing, cursor, and effects

Solusi:
    Executes single-frame CPU render: composite layers → apply effects → render cursor → output buffer
"""

from __future__ import annotations

from typing import Any, Callable

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CompositingBackend,
    CursorOverlayPort,
    EngineState,
    LayerCompositorPort,
    RenderConfig,
    WorldEntity,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    TimelineAggregate as TimelineEntity,
)


def execute_cpu_render(  # noqa: PLR0913, PLR0912
    world: WorldEntity,
    config: RenderConfig,
    timeline: TimelineEntity,
    video_port: Any,
    ui_renderer: Any | None,
    find_layer_fn: Callable,
    progress_callback: Callable[[EngineState, int, int, str], None] | None,
    camera: Any,
    media_output: Any,
    anim_controller_factory: Callable | None = None,
    compositor_factory: Callable | None = None,
    backend: CompositingBackend | None = None,
    cursor_overlay_adapter: CursorOverlayPort | None = None,
    layer_compositor_adapter: LayerCompositorPort | None = None,
) -> str:
    """
    Execute standard CPU render loop.
    """
    print(
        f"[CPURender] Starting render: {config.width}x{config.height} @ {config.fps}fps"
    )

    if not backend:
        raise RuntimeError(
            "backend (CompositingBackend) must be injected for CPU render"
        )

    # Get canvas dimensions from world
    canvas_width = world.width if hasattr(world, "width") else config.width
    canvas_height = world.height if hasattr(world, "height") else config.height

    # === 1. Initialize Components ===
    animator = _init_animator(anim_controller_factory, canvas_width, canvas_height)
    compositor = _init_compositor(compositor_factory, world, config, camera)

    # === 2. Calculate Total Frames ===
    total_frames = max(1, int(timeline.total_duration * config.fps))

    # === 3. Initialize Layers in Animator ===
    if animator and hasattr(animator, "initialize_layers"):
        layers = _collect_layers(world, find_layer_fn)
        if layers:
            animator.initialize_layers(layers)

    # === 4. Main Render Loop ===
    for frame_num in range(total_frames):
        current_time = frame_num / config.fps

        # A. Update Animation State
        layer_states = None
        if animator:
            layer_states = _update_animator(animator, current_time, timeline)

        # B. Compose Frame
        content_image = _compose_frame(
            compositor, layer_states, canvas_width, canvas_height, backend
        )

        # C. Render UI Overlay (Cursor, etc.)
        if cursor_overlay_adapter and hasattr(animator, "cursor_position"):
            # This is a simplified version of the PipelineManager logic
            cursor_pos = getattr(animator, "cursor_position", None)
            if cursor_pos:
                # Determine type - simple heuristic
                cursor_type = "hand"
                content_image = cursor_overlay_adapter.overlay_cursor(
                    content_image, cursor_pos, cursor_type, True
                )

        # D. Blending with any other UI from ui_renderer (Legacy support)
        if ui_renderer:
            ui_image = _render_ui(ui_renderer, current_time)
            if ui_image:
                content_image = backend.alpha_composite(content_image, ui_image)

        # E. Write Frame
        _write_frame(video_port, content_image, frame_num)

        # F. Emit Progress
        if progress_callback:
            percent = int((frame_num + 1) / total_frames * 100)
            progress_callback(
                EngineState.RENDERING,
                frame_num + 1,
                total_frames,
                f"Rendering frame {frame_num + 1}/{total_frames} ({percent}%)",
            )

    # === 5. Finalize Output ===
    _finalize_video(video_port)

    # Construct output path
    output_path = _resolve_output_path(config, media_output)
    print(f"[CPURender] Render complete: {output_path}")
    return output_path


def _init_animator(
    factory: Callable | None,
    width: int,
    height: int,
) -> Any | None:
    if factory is None:
        return None
    try:
        return factory(width, height)
    except Exception as e:
        print(f"[CPURender] Warning: Failed to create animator: {e}")
        return None


def _init_compositor(
    factory: Callable | None,
    world: WorldEntity,
    config: RenderConfig,
    camera: Any,
) -> Any | None:
    if factory is None:
        return None
    try:
        # The factory (from capability_wiring) expects (world, viewport)
        from src.core._02_capabilities._04_rendering.rendering_protocol import (
            SpatialCoordinate,
            SpatialDimension,
            Viewport,
        )

        viewport_dims = SpatialDimension(
            width=config.width, height=config.height, depth=0, unit="px"
        )
        viewport = Viewport(
            id="main_viewport",
            position=SpatialCoordinate(0, 0, 0),
            dimensions=viewport_dims,
            zoom_level=1.0,
            coordinate_space="canvas",
            constraints=[],
            children=[],
            parent_id=None,
        )
        return factory(world, viewport)
    except Exception as e:
        print(f"[CPURender] Warning: Failed to create compositor: {e}")
        return None


def _collect_layers(
    world: WorldEntity,
    find_layer_fn: Callable | None,
) -> list[Any]:
    _ = find_layer_fn  # reserved for future extension
    layers: list[Any] = []
    scene = getattr(world, "scene", None)
    if scene is None:
        return layers

    if hasattr(scene, "calculate_iterate_visible"):
        layers.extend(list(scene.calculate_iterate_visible()))
    elif hasattr(scene, "calculate_iterate_all"):
        layers.extend(list(scene.calculate_iterate_all()))
    elif hasattr(scene, "layers"):
        raw_layers = getattr(scene, "layers")
        if isinstance(raw_layers, list):
            layers.extend(raw_layers)
    return layers


def _update_animator(
    animator: Any,
    current_time: float,
    timeline: TimelineEntity,
) -> Any | None:
    try:
        if hasattr(animator, "update"):
            animator.update(current_time, timeline)
        if hasattr(animator, "get_states"):
            return animator.get_states()
    except Exception as e:
        print(f"[CPURender] Warning: Animator update failed: {e}")
    return None


def _compose_frame(
    compositor: Any | None,
    layer_states: Any,
    width: int,
    height: int,
    backend: CompositingBackend,
) -> Any:
    if compositor is None:
        return backend.create_blank(width, height, (0, 0, 0, 255))

    try:
        result = None
        if hasattr(compositor, "compose"):
            result = compositor.compose(layer_states)
        elif hasattr(compositor, "render_frame"):
            result = compositor.render_frame(layer_states)

        if result is not None:
            # Handle dictionary returns (standard pipeline format)
            if hasattr(result, "items"):
                if "final" in result:
                    return result["final"]
                elif "composite" in result:
                    return result["composite"]
                # Just return the first item found
                for _, v in result.items():
                    return v

            # Handle FrameObject returns
            if hasattr(result, "composite_image"):
                return result.composite_image
            if hasattr(result, "state"):
                return result.state

            # Assume it's a PIL Image or compatible object directly
            return result

    except Exception as e:
        print(f"[CPURender] Warning: Compositor failed: {e}")

    return backend.create_blank(width, height, (0, 0, 0, 255))


def _render_ui(
    ui_renderer: Any | None,
    current_time: float,
) -> Any | None:
    if ui_renderer is None:
        return None
    try:
        if hasattr(ui_renderer, "render"):
            return ui_renderer.render(current_time)
    except Exception as e:
        print(f"[CPURender] Warning: UI render failed: {e}")
    return None


def _write_frame(
    video_port: Any,
    frame: Any,
    frame_num: int,
) -> None:
    try:
        if hasattr(video_port, "add_frame"):
            video_port.add_frame(frame)
        elif hasattr(video_port, "write_frame"):
            video_port.write_frame(frame)
        else:
            print(
                "[CPURender] Warning: video_port has no add_frame/write_frame method."
            )
    except Exception as e:
        print(f"[CPURender] Error writing frame {frame_num}: {e}")


def _finalize_video(video_port: Any) -> None:
    if hasattr(video_port, "save"):
        video_port.save()
    if hasattr(video_port, "finalize"):
        video_port.finalize()


def _resolve_output_path(config: RenderConfig, media_output: Any) -> str:
    if media_output and hasattr(media_output, "final_frames_dir"):
        return str(media_output.final_frames_dir / "output.mp4")
    return config.output_path
