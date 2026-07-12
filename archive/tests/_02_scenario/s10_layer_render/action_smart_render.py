"""
Module: action_smart_render.py

Tujuan:
    Mengeksekusi test skenario render layer smart pipeline dari setup env s07.

Masalah:
    Action helper yang tertinggal tanpa metadata mempersulit tracing eksekusi render skenario.

Solusi:
    Memusatkan action execution logic agar test s07 menggunakan satu entry point yang terdokumentasi.
"""

from tests._00_foundation.domain_imports import (
    LayerRenderPipeline,
    TimelineEntity,
)

from .data_smart_render_mock import mock_get_image


def execute_render_loop(
    pipeline: LayerRenderPipeline,
    timeline: TimelineEntity,
    layers: list,
    total_frames: int,
    get_layer_image_fn=None,
) -> list:
    """Execute render loop for all layers."""
    manifests = []
    fps = 24  # Standard testing FPS

    # Use provided function or fallback to mock
    image_getter = get_layer_image_fn or mock_get_image

    for idx, layer in enumerate(layers):
        # Find time range for this layer
        layer_id_str = str(layer.id)
        layer_actions = [a for a in timeline.actions if str(a.layer_id) == layer_id_str]

        if layer_actions:
            action = layer_actions[0]
            start_frame = int(action.start_time * fps)
            end_frame = int((action.start_time + action.duration) * fps)
        else:
            action = None
            start_frame = 0
            end_frame = total_frames

        print(f"Rendering {layer.id}... ({start_frame}-{end_frame})")

        # DELEGATE TO PIPELINE
        manifest = pipeline.execute(
            layer=layer,
            get_layer_image=image_getter,
            timeline_info={
                "start_frame": start_frame,
                "end_frame": end_frame,
                "total_frames": total_frames,
                "action": action,
                "layer": layer,
                "index": idx + 1,  # Pass sequence index
            },
        )
        manifests.append(manifest)

    return manifests
