"""
Module: layer_render_pipeline_module.py

Tujuan:
    Layer sequence → Rendered layer frames

Masalah:
    Each layer needs individual rendering before composition

Solusi:
    Per-layer rendering pipeline: decode → transform → effect → cache for composition
"""

from __future__ import annotations

import os
from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    AnimatorProtocol as AnimationController,
)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerEntity,
    LayerManifest,
    LayerRenderConfig,
    MediaOutputPath,
)

from ..rendering_protocol import RenderLoopContext
from .frame_processor import process_frame_action, render_frame
from .render_orchestrator_module import FrameOutputPort


def _LayerRenderPipeline____init__(
    self,
    config: LayerRenderConfig,
    animation_service: AnimationController,
    exr_port: FrameOutputPort | None = None,
    video_port: FrameOutputPort | None = None,
    media_output: MediaOutputPath | None = None,
    cursor_port: Any | None = None,
):
    self.config = config
    self.service = animation_service
    self.exr_port = exr_port
    self.video_port = video_port
    self.media_output = media_output
    self.cursor_port = cursor_port


def _LayerRenderPipeline___sanitize_folder_name(self, layer_id: str) -> str:
    """Convert layer ID to safe folder name."""
    return layer_id.replace(" ", "_").replace("/", "_").lower()


def _LayerRenderPipeline___setup_output_folder(self, layer: LayerEntity) -> str:
    """Determine and create the output directory."""
    if self.media_output:
        folder_path = str(
            self.media_output.calculate_animation_frames_dir(str(layer.id))
        )
    else:
        folder_name = self._sanitize_folder_name(layer.id)
        folder_path = os.path.join(self.config.output_dir, folder_name)
    os.makedirs(folder_path, exist_ok=True)
    return folder_path


def _LayerRenderPipeline___execution_loop(
    self, ctx: RenderLoopContext
) -> list[tuple[int, int]]:
    """Run the main render loop."""
    hold_ranges: list[tuple[int, int]] = []
    for f in range(ctx.start, ctx.end):
        time = f / ctx.fps
        self.service.reset_frame_state()
        process_frame_action(self.service, time, ctx.action)
        frame_obj = render_frame(f, ctx.layer, ctx.get_layer_image, self.service)
        if self.media_output:
            frame_path = str(
                self.media_output.calculate_animation_frame_path(str(ctx.layer.id), f)
            )
        else:
            frame_path = os.path.join(ctx.folder_path, f"frame_{f:04d}.exr")
        if frame_obj.frame_type == "active":
            if self.exr_port:
                self.exr_port.write_frame(frame_obj, frame_path)
            if self.video_port:
                self.video_port.write_frame(frame_obj, frame_path)
    return hold_ranges


def _LayerRenderPipeline__execute(
    self,
    layer: LayerEntity,
    get_layer_image: Callable[[LayerEntity], Any],
    timeline_info: dict[str, Any],
) -> LayerManifest:
    """
    Execute the render pipeline for a single layer.
    """
    start_frame = timeline_info.get("start_frame", 0)
    end_frame = timeline_info.get("end_frame", 100)
    action = timeline_info.get("action")
    folder_path = self._setup_output_folder(layer)
    self.service.calculate_initialize_layers([layer])

    # Initialize video recording if video_port supports it
    if self.video_port and hasattr(self.video_port, "start_recording"):
        try:
            if self.media_output and hasattr(
                self.media_output, "calculate_test_output_path"
            ):
                output_path = str(
                    self.media_output.calculate_test_output_path(
                        "s10_layer_render", "test_smart_render_execution"
                    )
                )
                if not output_path.endswith((".mp4", ".avi", ".mkv", ".webm")):
                    output_path += ".mp4"
            elif self.media_output and hasattr(
                self.media_output, "calculate_output_path"
            ):
                output_path = str(
                    self.media_output.calculate_output_path(str(layer.id))
                )
            else:
                output_path = os.path.join(folder_path, "output.mp4")
            self.video_port.start_recording(
                output_path=output_path,
                size=(self.config.canvas_width, self.config.canvas_height),
                fps=self.config.fps,
            )
        except Exception as e:
            import logging

            logging.getLogger(__name__).warning(f"Failed to start video recording: {e}")

    ctx = RenderLoopContext(
        start=start_frame,
        end=end_frame,
        fps=self.config.fps,
        layer=layer,
        action=action,
        get_layer_image=get_layer_image,
        folder_path=folder_path,
    )
    hold_ranges = self._execution_loop(ctx)
    if self.video_port:
        self.video_port.finalize()
    anim_type = (
        action.action_type.value
        if action and hasattr(action, "action_type")
        else "static"
    )
    return LayerManifest(
        id=str(layer.id),
        name=layer.name,
        sequence_folder=folder_path,
        animation_type=anim_type,
        visible_range=(start_frame, end_frame),
        hold_frames=hold_ranges,
    )


def LayerRenderPipeline(*args, **kwargs):
    """Factory compatibility wrapper replacing class `LayerRenderPipeline`."""
    _obj = SimpleNamespace(_capability_name="LayerRenderPipeline")
    setattr(
        _obj,
        "_sanitize_folder_name",
        MethodType(_LayerRenderPipeline___sanitize_folder_name, _obj),
    )
    setattr(
        _obj,
        "_setup_output_folder",
        MethodType(_LayerRenderPipeline___setup_output_folder, _obj),
    )
    setattr(
        _obj, "_execution_loop", MethodType(_LayerRenderPipeline___execution_loop, _obj)
    )
    setattr(_obj, "execute", MethodType(_LayerRenderPipeline__execute, _obj))
    _LayerRenderPipeline____init__(_obj, *args, **kwargs)
    return _obj
