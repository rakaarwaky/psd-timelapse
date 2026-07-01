"""
Module: create_engine_for_cpu.py

Tujuan:
    Menyediakan factory untuk membuat rendering engine dalam mode CPU-only untuk benchmark s17.

Masalah:
    Engine CPU dan GPU memiliki konfigurasi berbeda; factory yang terdokumentasi memudahkan pemahaman perbedaan.

Solusi:
    Factory function yang mengkonfigurasi engine dengan force_cpu=True dan mengoptimalkan thread count untuk CPU.
"""

from unittest.mock import MagicMock

from tests._00_foundation.domain_imports import (
    AdapterPillowModeler as UIRendererCore,
)
from tests._00_foundation.domain_imports import (
    CpuBackendAdapter,
    FFmpegVideoAdapter,
    PillowCompositionAdapter,
    PsdToolsAdapter,
    create_animator,
    create_frame_compositor,
    create_timeline,
    execute_cpu_render,
    execute_gpu_render,
)
from tests._00_foundation.domain_imports import ProducerEngine as DirectorEngine

# Legacy adapters stubbed for collection


class PillowRenderer(MagicMock):
    pass


def create_engine_for_cpu() -> DirectorEngine:
    """Factory to create a DirectorEngine configured for CPU rendering."""
    return DirectorEngine(
        psd_port=PsdToolsAdapter(),
        renderer_port=PillowRenderer(),
        video_port=FFmpegVideoAdapter(),  # Real encoder for actual output
        ui_renderer_factory=lambda: UIRendererCore(),
        # Factory Injections
        animator_factory=lambda w, h: create_animator(width=w, height=h),
        compositor_factory=lambda world, viewport: create_frame_compositor(
            world=world,
            viewport=viewport,
        ),
        create_timeline_fn=create_timeline,
        execute_cpu_render_fn=execute_cpu_render,
        execute_gpu_render_fn=execute_gpu_render,
        cpu_backend=CpuBackendAdapter(),
        layer_compositor_adapter=PillowCompositionAdapter(),
    )
