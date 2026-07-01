"""
Module: service_render_workflow.py

Tujuan:
    Menyediakan service helper untuk menjalankan render workflow post-drag dalam skenario s16.

Masalah:
    Render workflow yang complex sulit di-trace jika tidak ada service helper yang mendokumentasikan langkah-langkahnya.

Solusi:
    Service helper yang mengorkestrasi sequence: animator.update, compositor.compose, output.save.
"""

from collections.abc import Callable

from .context_render import RenderContext
from .service_animator_update import update_animation_state


def run_render_loop(
    frames: int,
    fps: int,
    context: RenderContext,
    save_callback: Callable,
) -> None:
    """Execute the frame generation loop."""
    print(f"Rendering {frames} frames...")

    for f in range(frames):
        time = f / fps
        update_animation_state(time, context.timeline, context.animator)

        # Compose
        layer_states = {
            layer.id: context.animator.get_layer_state(layer.id)
            for layer in context.layers
        }

        # Helper lambda for layer lookup
        def find_layer(lid, ls=context.layers):
            return next((x for x in ls if x.id == lid), None)

        # Pass current_time and timeline_actions for cursor tracking
        img = context.compositor.compose_psd_content(
            layer_states,
            find_layer,
            current_time=time,
            timeline_actions=context.timeline.actions,
        )

        # Save frame
        save_callback(img, f)

        # DEBUG: Print alpha of a pixel in the center of the yellow box area
        debug_frame_idx = 150
        if f == debug_frame_idx:  # Mid-animation frame
            px = img.getpixel((450, 400))  # Approximate center of yellow box
            print(f"DEBUG FRAME {f}: Pixel at (450,400) = {px}")
            for layer in context.layers:
                pos = context.animator.get_layer_state(layer.id).position
                print(f"DEBUG FRAME {f}: Layer {layer.name} pos = {pos}")
