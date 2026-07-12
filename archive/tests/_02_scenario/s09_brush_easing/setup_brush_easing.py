"""
Module: setup_brush_easing.py

Tujuan:
    Menyediakan setup fixture untuk test skenario brush easing (s10): env, component wiring, dan output dir.

Masalah:
    Setup terdistribusi mempersulit onboarding test baru dan meningkatkan risiko setup drift.

Solusi:
    Memusat setup logic di satu module sehingga test s10 cukup import dan call satu fungsi.
"""

from tests._00_foundation.domain_imports import (
    CompositorDependencies,
    CpuBackendAdapter,
    DirectorEngine,
    FFmpegVideoAdapter,
    PillowCompositionAdapter,
    create_animator,
    create_frame_compositor,
    create_timeline,
    execute_cpu_render,
    execute_gpu_render,
)
from tests._00_foundation.helper_test_output import get_output_dir

from .data_easing_config import FPS, LAYERS_CONFIG, SCENE_HEIGHT, SCENE_WIDTH
from .mock_psd_adapter import EasingMockPsdPort
from .mock_ui_adapter import ui_factory


def _generate_progressive_mask(  # noqa: PLR0913
    layer_size,
    path,
    progress: float,
    brush_size: float,
    blur_radius: float = 15.0,
    layer_origin=None,
    image_processor=None,
):
    """Simple deterministic reveal mask for scenario comparison."""
    _ = (path, brush_size, layer_origin)
    width, height = layer_size
    clamped = max(0.0, min(1.0, float(progress)))

    if not image_processor:
        from tests._00_foundation.domain_imports import Adapter_Pillow_Image

        image_processor = Adapter_Pillow_Image()

    mask = image_processor.create_empty_image(
        int(width), int(height), color=0, mode="L"
    )
    reveal_width = max(1, int(round(width * clamped)))

    mask = image_processor.draw_rectangle(
        mask,
        (0, 0),
        (reveal_width, int(height)),
        color=255,
        outline=None,
        width=1,
    )

    if blur_radius > 0:
        mask = image_processor.gaussian_blur(mask, radius=min(float(blur_radius), 12.0))

    return mask


def setup_easing_test_env(test_case):
    """Initialize test environment with DirectorEngine and adapters."""
    if not hasattr(test_case, "output_dir") or not test_case.output_dir:
        test_case.output_dir = get_output_dir(test_case)  # Auto-detect!

    # IMPORTANT: Use real infrastructure adapter (FFmpeg) for scenario validation.
    # Test must validate src behavior, not custom test adapter behavior.
    output_path = test_case.output_dir / "brush_easing.mp4"
    test_case.video_port = FFmpegVideoAdapter()
    test_case.video_port.start_recording(
        output_path=str(output_path),
        size=(SCENE_WIDTH, SCENE_HEIGHT),
        fps=FPS,
        codec="mpeg4",
        quality="high",
    )

    test_case.psd_port = EasingMockPsdPort(LAYERS_CONFIG)

    # Initialize CPU backend and adapters
    backend = CpuBackendAdapter()
    layer_comp = PillowCompositionAdapter()
    deps = CompositorDependencies(
        mask_generator_fn=_generate_progressive_mask,
        path_generator_fn=lambda *args, **kwargs: None,
    )

    def easing_compositor_factory(world, viewport):
        return create_frame_compositor(world, viewport, dependencies=deps)

    test_case.engine = DirectorEngine(
        psd_port=test_case.psd_port,
        video_port=test_case.video_port,
        ui_renderer_factory=ui_factory,
        create_timeline_fn=create_timeline,
        execute_cpu_render_fn=execute_cpu_render,
        execute_gpu_render_fn=execute_gpu_render,
        animator_factory=create_animator,
        compositor_factory=easing_compositor_factory,
        cpu_backend=backend,
        layer_compositor_adapter=layer_comp,
    )
