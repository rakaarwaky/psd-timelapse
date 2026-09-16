"""Benchmark suite for Interaction UI capability operations."""

from PIL import Image

from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasRect,
    InteractionFrameContext,
    ScreenSpaceTransform,
)

_OUTPUT = (1080, 1920)
_SCENE = (1500, 1500)
_ORIGIN = (60, 210)
_DOC_RECT = (60, 180, 960, 1680)

_MANIFEST_LAYERS: list[dict[str, object]] = [
    {
        "id": "layer_0_0",
        "name": "mockup only hoodie",
        "animation_type": "none",
        "visible_range": [0, 90],
    },
    {
        "id": "layer_0_1",
        "name": "design left",
        "animation_type": "brush",
        "source_direction": "top",
        "visible_range": [0, 90],
        "bounds": {"x": 160.0, "y": 756.0, "width": 130.0, "height": 284.0},
    },
    {
        "id": "layer_0_3",
        "name": "design center",
        "animation_type": "drag",
        "source_direction": "bottom",
        "visible_range": [90, 180],
        "bounds": {"x": 406.0, "y": 482.0, "width": 746.0, "height": 674.0},
    },
]

_ANIMATOR_LAYERS: dict[str, object] = {
    "layer_0_1": {
        "brush_keyframes": [
            {"frame": f, "pressure": float(f) / 90.0, "size": 32.0, "opacity": 1.0}
            for f in range(91)
        ],
        "motion_keyframes": [
            {"frame": f, "x": 225.0, "y": 756.0 + f * 3.0, "opacity": 1.0}
            for f in range(91)
        ],
    },
    "layer_0_3": {
        "drag_keyframes": [
            {"frame": 90 + f, "x": 779.0, "y": 1800.0 - f * 10.0} for f in range(91)
        ],
        "motion_keyframes": [
            {"frame": 90 + f, "x": 779.0, "y": 1800.0 - f * 10.0, "opacity": 1.0}
            for f in range(91)
        ],
    },
}

_LAYER_IMAGES: dict[str, tuple[tuple[int, int, int, int], object]] = {
    "mockup only hoodie": (
        (145, 80, 1399, 1378),
        Image.new("RGBA", (1254, 1298), (200, 180, 50, 255)),
    ),
    "design left": (
        (160, 756, 290, 1040),
        Image.new("RGBA", (130, 284), (255, 0, 0, 255)),
    ),
    "design center": (
        (406, 482, 1152, 1156),
        Image.new("RGBA", (746, 674), (0, 255, 0, 255)),
    ),
}

_SCREEN_TRANSFORM = ScreenSpaceTransform.from_source_bounds(
    (145, 80, 1399, 1378), _DOC_RECT, fit_factor=0.92
)


def test_bench_generate_interaction_ui_brush_frame(benchmark, tmp_path):
    """Benchmark Interaction UI rendering for active brush tool frame."""
    interaction_ui = CapabilitiesInteractionUI()
    tex_dir = tmp_path / "textures_brush"
    context = _frame_context(tex_dir)

    benchmark(interaction_ui.generate_interaction_ui, context, 45)


def test_bench_generate_interaction_ui_drag_frame(benchmark, tmp_path):
    """Benchmark Interaction UI rendering for active drag cursor frame."""
    interaction_ui = CapabilitiesInteractionUI()
    tex_dir = tmp_path / "textures_drag"
    context = _frame_context(tex_dir)

    benchmark(interaction_ui.generate_interaction_ui, context, 135)


def _frame_context(tex_dir) -> InteractionFrameContext:
    """Build the run-static interaction context shared by both benches."""
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN, CanvasRect(*_DOC_RECT)
    )
    return InteractionFrameContext(
        output_size=_OUTPUT,
        layer_images=_LAYER_IMAGES,
        manifest_layers=_MANIFEST_LAYERS,
        animator_layers=_ANIMATOR_LAYERS,
        texture_dir=tex_dir,
        scene_size=_SCENE,
        scene_origin=_ORIGIN,
        document_rect=_DOC_RECT,
        screen_transform=_SCREEN_TRANSFORM,
        canvas_mapping=mapping,
    )
