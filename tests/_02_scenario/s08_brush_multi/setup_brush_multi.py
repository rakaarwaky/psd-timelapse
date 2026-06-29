"""
Tujuan: Menyiapkan environment brush_multi agar menguji jalur render SRC secara nyata.
Masalah: Mask generator lokal lama membuat reveal sederhana sehingga arah brush tidak terlihat.
Solusi: Gunakan generate_reveal_mask dari SRC lewat bootstrap facade dan motion_path per action.
"""

from tests._00_foundation.domain_imports import (
    CompositorDependencies,
    CpuBackendAdapter,
    DirectorEngine,
    FFmpegVideoAdapter,
    PillowCompositionAdapter,
    create_animator,
    create_frame_compositor,
    generate_reveal_mask,
    create_timeline,
    execute_cpu_render,
    execute_gpu_render,
)
from tests._00_foundation.helper_test_output import get_output_dir

from .data_config_layers import LAYERS_CONFIG
from .mock_psd_adapter import MockPsdPort


def setup_test_env(test_case):
    """Initialize test environment with DirectorEngine and adapters."""
    if not hasattr(test_case, "output_dir") or not test_case.output_dir:
        test_case.output_dir = get_output_dir(test_case)  # Auto-detect!

    # IMPORTANT: Use real infrastructure adapter (FFmpeg) for scenario validation.
    # Test must validate src behavior, not custom test adapter behavior.
    output_path = test_case.output_dir / "brush_multi.mp4"
    test_case.video_port = FFmpegVideoAdapter()
    test_case.video_port.start_recording(
        output_path=str(output_path),
        size=(800, 600),
        fps=30,
        codec="mpeg4",
        quality="high",
    )

    test_case.psd_port = MockPsdPort(LAYERS_CONFIG)

    # Initialize CPU backend and adapters
    backend = CpuBackendAdapter()
    layer_comp = PillowCompositionAdapter()
    deps = CompositorDependencies(
        mask_generator_fn=generate_reveal_mask,
        path_generator_fn=lambda *args, **kwargs: kwargs.get("path"),
    )

    def brush_compositor_factory(world, viewport):
        return create_frame_compositor(world, viewport, dependencies=deps)

    test_case.engine = DirectorEngine(
        psd_port=test_case.psd_port,
        video_port=test_case.video_port,
        ui_renderer_factory=lambda: None,
        create_timeline_fn=create_timeline,
        execute_cpu_render_fn=execute_cpu_render,
        execute_gpu_render_fn=execute_gpu_render,
        animator_factory=create_animator,
        compositor_factory=brush_compositor_factory,
        cpu_backend=backend,
        layer_compositor_adapter=layer_comp,
    )
