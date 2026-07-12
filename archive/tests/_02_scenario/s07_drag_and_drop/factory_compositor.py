"""
Tujuan: Menyediakan factory compositor untuk skenario drag-and-drop.
Masalah: Import langsung dari src.core melanggar aturan boundary test via bootstrap.
Solusi: Semua dependency compositor diambil dari testing bootstrap facade.
"""

from types import MethodType, SimpleNamespace

from tests._00_foundation.domain_imports import (
    CompositorDependencies,
    FrameCompositor,
    ViewportEntity,
    WorldEntity,
    create_frame_compositor,
)
from tests._00_foundation.mock_layer_factory import MockGrid
from tests._00_foundation.mock_renderer_factory import MockRenderer


def create_compositor(
    world: WorldEntity,
    layers: list[MockGrid],
    width: int,
    height: int,
    fps: int,
    cursor_drawer=None,
) -> FrameCompositor:
    """Initialize compositor and preload layer cache with optional cursor drawer."""
    viewport = ViewportEntity(output_width=width, output_height=height)

    # Create dependencies with cursor drawer injected
    if cursor_drawer:
        deps = CompositorDependencies(
            draw_brush_cursor_ui_fn=cursor_drawer,
            draw_drag_cursor_ui_fn=cursor_drawer,
        )
        compositor = create_frame_compositor(world, viewport, dependencies=deps)
    else:
        compositor = create_frame_compositor(world, viewport)

    compositor.layer_service.clear_cache()
    for layer in layers:
        compositor.layer_service._layer_cache[layer.id] = layer._create_mock_image()

    return compositor


def create_renderer() -> MockRenderer:
    """Create a mock renderer with cursor asset."""
    import os

    asset_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..")
    return MockRenderer(asset_dir=asset_dir)


def create_cursor_drawer(renderer: MockRenderer):
    """Create a cursor drawing callback that matches the compositor's drag cursor signature.

    The compositor calls: draw_drag_cursor_ui_fn(frame, x, y)
    We delegate to MockRenderer.render_cursor which handles the actual asset rendering.
    """

    def _draw_cursor(frame, x, y):
        cursor_state = SimpleNamespace()
        cursor_state.position = SimpleNamespace(x=x, y=y)
        return renderer.render_cursor([], cursor_state, frame)

    return _draw_cursor
