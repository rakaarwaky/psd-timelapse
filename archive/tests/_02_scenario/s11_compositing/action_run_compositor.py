"""
Module: action_run_compositor.py

Tujuan:
    Mengeksekusi compositing pipeline dari render states hingga output frame dalam skenario s08.

Masalah:
    Action file tanpa metadata mempersulit debugging ketika skenario gagal dalam CI/CD pipeline.

Solusi:
    Memusat action execution compositing agar mudah ditelusuri dan di-debug.
"""

from .domain_cursor_state import SimpleCursorState
from .service_animator_update import update_animations_for_frame


def run_compositor_loop(  # noqa: PLR0913
    total_frames,
    fps,
    timeline,
    anim_controller,
    world,
    compositor,
    dynamic_cursor_renderer,
    app_ui_renderer,
    pipeline_manager,
    helper,
):
    """Execute the render loop."""
    print(f"Rendering {total_frames} frames...")

    # Build UI layer data
    ui_layer_data = [
        {"name": layer.name, "visible": layer.visible, "locked": False, "id": layer.id}
        for layer in world.scene.calculate_iterate_all()
    ]

    # Static UI
    static_ui_frame = app_ui_renderer.render_frame(
        canvas_content=compositor.image_processor.create_empty_image(
            world.width, world.height, (0, 0, 0, 0)
        ),
        layers=ui_layer_data,
    )

    # Render Loop
    for frame_num in range(total_frames):
        current_time = frame_num / fps

        update_animations_for_frame(timeline, anim_controller, current_time)

        # Get states & compose content
        layer_states = {
            layer.id: anim_controller.get_layer_state(layer.id)
            for layer in world.scene.calculate_iterate_all()
        }

        content_frame = compositor.compose_psd_content(
            layer_states=layer_states,
            find_layer_func=lambda lid: next(
                (x for x in world.scene.calculate_iterate_all() if x.id == lid), None
            ),
        )

        # Dynamic Cursor
        if anim_controller.cursor_position:
            cursor_state = SimpleCursorState(anim_controller.cursor_position)
            dynamic_cursor_renderer.render_cursor(
                ui_layer_data, cursor_state, content_frame
            )

        # Final Composite
        final_frame = pipeline_manager.compose_frame(
            static_ui=static_ui_frame, psd_content=content_frame
        )

        helper.write_frame(final_frame, save_to_gif=False)

    helper.finalize()
    print("Video saved.")
