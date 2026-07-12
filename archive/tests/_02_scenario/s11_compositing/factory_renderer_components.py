"""
Module: factory_renderer_components.py

Tujuan:
    Menyediakan factory untuk membangun komponen renderer (image processor, camera, viewport) dalam test compositing.

Masalah:
    Instantiasi komponen berulang di setiap test mempersulit setup dan meningkatkan risiko konfigurasi yang salah.

Solusi:
    Factory function yang mengembalikan tuple komponen yang sudah terkonfigurasi untuk skenario compositing.
"""

from tests._00_foundation.domain_imports import (
    AdapterPillowModeler as UIRendererCore,
    Adapter_Pillow_Image as AdapterPillowImage,
    CpuBackendAdapter as PillowBackend,
    FrameCompositor,
    PipelineManager,
    ViewportEntity,
)
from tests._00_foundation.mock_renderer_factory import (
    DynamicCursorRenderer,
)

from .service_compositor_cache import initialize_compositor_cache


def create_renderer_components(world, all_layers_list):
    """Initialize all renderer components."""
    viewport = ViewportEntity(world.width, world.height, 30)
    image_processor = AdapterPillowImage()
    compositor = FrameCompositor(world, viewport, image_processor=image_processor)
    initialize_compositor_cache(world, compositor)

    dynamic_cursor_renderer = DynamicCursorRenderer()
    app_ui_renderer = UIRendererCore()

    pipeline_cfg = None
    canvas_backend = PillowBackend()
    pipeline_manager = PipelineManager(pipeline_cfg, backend=canvas_backend)

    return (
        compositor,
        dynamic_cursor_renderer,
        app_ui_renderer,
        pipeline_manager,
    )
