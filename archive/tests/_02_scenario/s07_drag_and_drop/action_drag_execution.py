"""
Module: action_drag_execution.py

Tujuan:
    Mengeksekusi skenario drag-and-drop: mensimulasikan user dragging layer dan memvalidasi reorder timeline.

Masalah:
    Action helper tanpa metadata mempersulit debugging saat drag-and-drop skenario gagal.

Solusi:
    Memusat drag execution logic agar mudah ditelusuri mana bagian yang menyebabkan kegagalan.
"""

from . import (
    context_render,
    factory_animator,
    factory_compositor,
    factory_scene,
    factory_timeline,
    service_render_workflow,
)


def execute_drag_sequence(helper):
    """Execute the full drag and drop animation test sequence."""
    print("\n--- Starting Drag and Drop Test ---")

    # 1. Setup Domain Entities
    layers = factory_scene.create_layers()
    world = factory_scene.create_world(layers)
    timeline = factory_timeline.create_timeline(layers)
    animator = factory_animator.create_initialized_animator(layers)
    renderer = factory_compositor.create_renderer()

    # Create cursor drawer and inject into compositor
    cursor_drawer = factory_compositor.create_cursor_drawer(renderer)
    compositor = factory_compositor.create_compositor(
        world, layers, 800, 600, 30, cursor_drawer=cursor_drawer
    )

    # 2. Run Render Loop
    fps = 30
    total_frames = int(11.0 * fps)

    def save_frame(img, frame_idx):
        helper.write_frame(img, save_to_gif=(frame_idx % 2 == 0))

    context = context_render.RenderContext(
        timeline=timeline,
        animator=animator,
        compositor=compositor,
        layers=layers,
        renderer=renderer,
    )

    service_render_workflow.run_render_loop(
        frames=total_frames,
        fps=fps,
        context=context,
        save_callback=save_frame,
    )
