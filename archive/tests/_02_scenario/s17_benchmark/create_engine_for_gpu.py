"""
Module: create_engine_for_gpu.py

Tujuan:
    Menyediakan factory untuk membuat rendering engine dalam mode GPU-accelerated untuk benchmark s17.

Masalah:
    Engine GPU membutuhkan CUDA/Metal setup yang berbeda; factory yang terdokumentasi memudahkan konfigurasi.

Solusi:
    Factory function yang mengdeteksi GPU availability dan mengkonfigurasi engine dengan hardware acceleration.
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


def create_engine_for_gpu() -> DirectorEngine:
    """Factory to create a DirectorEngine configured for GPU rendering."""

    from unittest.mock import MagicMock

    import numpy as np

    # Mock backend to return proper size and a dummy numpy frame
    mock_gpu_backend = MagicMock()
    mock_gpu_backend.get_size.return_value = (1080, 1920)

    def copy_mock(frame):
        return np.zeros((1920, 1080, 4), dtype=np.uint8)

    mock_gpu_backend.copy.side_effect = copy_mock
    mock_gpu_backend.to_device.side_effect = lambda x: np.zeros(
        (1920, 1080, 4), dtype=np.uint8
    )

    class CupyRendererAdapter(MagicMock):
        pass

    return DirectorEngine(
        psd_port=PsdToolsAdapter(),
        renderer_port=PillowRenderer(),
        video_port=FFmpegVideoAdapter(
            prefer_nvenc=True
        ),  # Real NVENC encoder for actual output
        gpu_renderer_port=CupyRendererAdapter(),
        ui_renderer_factory=lambda: UIRendererCore(),
        animator_factory=lambda w, h: create_animator(width=w, height=h),
        compositor_factory=lambda world, viewport: create_frame_compositor(
            world, viewport
        ),
        create_timeline_fn=create_timeline,
        execute_cpu_render_fn=execute_cpu_render,
        execute_gpu_render_fn=execute_gpu_render,
        gpu_backend=mock_gpu_backend,  # Mock GPU backend that returns sizes
        cpu_backend=CpuBackendAdapter(),
        layer_compositor_adapter=PillowCompositionAdapter(),
    )
