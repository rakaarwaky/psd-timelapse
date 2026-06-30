"""
Module: layer_renderer_logic.py

Tujuan:
    Layer entity → Rendered layer image

Masalah:
    Layer rendering involves decoding, transforming, and format conversion

Solusi:
    Core logic for rendering a single layer: decode PSD → apply transforms → output image
"""

import os
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerEntity,
    LayerManifest,
    LayerRenderConfig,
)

if TYPE_CHECKING:
    FrameOutputPort = Any


def sanitize_folder_name(layer_id: str) -> str:
    """Convert layer ID to safe folder name."""
    return layer_id.replace(" ", "_").replace("/", "_").lower()


def render_layer_logic(  # noqa: PLR0913
    config: LayerRenderConfig,
    service: Any,
    layer: LayerEntity,
    get_layer_image: Callable[[LayerEntity], Any],
    timeline_info: dict[str, Any],
    exr_port: "FrameOutputPort | None" = None,
    video_port: "FrameOutputPort | None" = None,
) -> LayerManifest:
    """
    Render a single layer using pure state generator and injected ports.
    """
    # Prepare output path
    folder_name = sanitize_folder_name(layer.id)
    folder_path = os.path.join(config.output_dir, folder_name)
    os.makedirs(folder_path, exist_ok=True)

    start_frame = timeline_info.get("start_frame", 0)
    end_frame = timeline_info.get("end_frame", 100)
    total_frames = timeline_info.get("total_frames", 100)

    blank_count = 0
    hold_ranges = []  # type: ignore[var-annotated]

    # Iterate pure states
    for frame_data in service.generate_frames(layer, get_layer_image, timeline_info):
        frame_path = os.path.join(
            folder_path, f"frame_{frame_data.frame_number:04d}.exr"
        )

        # Delegate I/O to ports
        if frame_data.frame_type == "blank":
            blank_count += 1
            if video_port and frame_data.image:
                video_port.write_frame(frame_data, frame_path)

        else:
            # Active or Hold
            if exr_port:
                exr_port.write_frame(frame_data, frame_path)

            if video_port and frame_data.image:
                video_port.write_frame(frame_data, frame_path)

    # Finalize
    if video_port:
        video_port.finalize()

    return LayerManifest(
        layer_id=layer.id,
        folder_path=folder_path,
        total_frames=total_frames,
        visible_range=(start_frame, end_frame),
        hold_ranges=hold_ranges,
        blank_frames=blank_count,
    )
