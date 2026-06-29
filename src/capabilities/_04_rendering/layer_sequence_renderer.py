"""
Module: layer_sequence_renderer.py

Tujuan:
    Layer list + timeline → Sequentially rendered layer frames

Masalah:
    Layers must be rendered in timeline order with proper state transitions

Solusi:
    Renders layers in timeline sequence, manages state between consecutive layers
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from types import MethodType, SimpleNamespace
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering.rendering_protocol import MediaOutputPath

if TYPE_CHECKING:
    from src.core._02_capabilities._04_rendering.rendering_protocol import (
        FrameOutputPort,
        LayerEntity,
        RenderOrchestratorConfig,
        WorldEntity,
    )


from src.core._02_capabilities._04_rendering.rendering_protocol import (
    AnimatorProtocol as AnimationController,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerRenderConfig,
    iterate_layer_states,
)


def _LayerSequenceRenderer____init__(
    self,
    config: RenderOrchestratorConfig,
    exr_output: FrameOutputPort | None,
    video_output: FrameOutputPort | None,
    world: "WorldEntity | None" = None,
):
    """
    Initialize the layer sequence renderer.

    Args:
        config: Render orchestrator configuration.
        exr_output: Port for writing EXR frames (optional).
        video_output: Port for writing video frames (optional).
        world: World aggregate containing canvas dimensions (optional).
    """
    self.config = config
    self.exr_output = exr_output
    self.video_output = video_output
    self.world = world


def _LayerSequenceRenderer___get_canvas_dimensions(self) -> tuple[int, int]:
    """
    Get canvas dimensions from world or config.

    Priority:
    1. World aggregate dimensions (if available)
    2. Config dimensions (fallback)

    Returns:
        Tuple of (width, height) in pixels.
    """
    if self.world is not None:
        if hasattr(self.world, "dimensions"):
            return self.world.dimensions
        if hasattr(self.world, "width") and hasattr(self.world, "height"):
            return (self.world.width, self.world.height)
    return (self.config.width, self.config.height)


def _LayerSequenceRenderer__render(
    self,
    layer: "LayerEntity",
    get_layer_image: Callable[..., Any],
    timeline_info: dict[str, Any],
) -> dict[str, Any]:
    """
    Render a single layer's animation sequence.

    Args:
        layer: The layer entity to render.
        get_layer_image: Function to retrieve layer image data.
        timeline_info: Timeline information (duration, keyframes, etc).

    Returns:
        Manifest dict with layer render info including frame counts and paths.
    """
    output_path_obj = Path(self.config.output_dir)
    media_path = MediaOutputPath(
        base_path=str(output_path_obj.parent), project_id=output_path_obj.name
    )
    media_path.ensure_layer_structure(layer.id)
    folder_path = str(media_path.calculate_animation_frames_dir(layer.id))
    canvas_width, canvas_height = self._get_canvas_dimensions()
    layer_render_config = LayerRenderConfig(
        output_dir=self.config.output_dir,
        fps=self.config.fps,
        canvas_width=canvas_width,
        canvas_height=canvas_height,
        use_symlinks_for_hold=self.config.use_symlinks_for_hold,
        enable_video=self.config.enable_video,
    )
    controller = AnimationController(
        layer_render_config.canvas_width, layer_render_config.canvas_height
    )
    controller.calculate_initialize_layers([layer])
    blank_count = 0
    active_count = 0
    hold_count = 0
    for frame_data in iterate_layer_states(layer, timeline_info, controller):
        frame_path = str(
            media_path.calculate_animation_frame_path(layer.id, frame_data.frame_number)
        )
        if frame_data.frame_type == "blank":
            blank_count += 1
            if self.video_output and frame_data.image:
                self.video_output.write_frame(frame_data, frame_path)
        elif frame_data.frame_type == "hold":
            hold_count += 1
            if self.exr_output:
                self.exr_output.write_frame(frame_data, frame_path)
            if self.video_output and frame_data.image:
                self.video_output.write_frame(frame_data, frame_path)
        else:
            active_count += 1
            if self.exr_output:
                self.exr_output.write_frame(frame_data, frame_path)
            if self.video_output and frame_data.image:
                self.video_output.write_frame(frame_data, frame_path)
    video_path = None
    if self.video_output:
        video_path = self.video_output.finalize()
    return {
        "layer_id": layer.id,
        "folder_path": folder_path,
        "video_path": video_path,
        "total_frames": blank_count + active_count + hold_count,
        "blank_frames": blank_count,
        "active_frames": active_count,
        "hold_frames": hold_count,
        "canvas_dimensions": {"width": canvas_width, "height": canvas_height},
    }


def LayerSequenceRenderer(*args, **kwargs):
    """Factory compatibility wrapper replacing class `LayerSequenceRenderer`."""
    _obj = SimpleNamespace(_capability_name="LayerSequenceRenderer")
    setattr(
        _obj,
        "_get_canvas_dimensions",
        MethodType(_LayerSequenceRenderer___get_canvas_dimensions, _obj),
    )
    setattr(_obj, "render", MethodType(_LayerSequenceRenderer__render, _obj))
    _LayerSequenceRenderer____init__(_obj, *args, **kwargs)
    return _obj
