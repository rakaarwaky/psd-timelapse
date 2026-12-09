"""Benchmark suite for Photoshop UI capability operations."""

from PIL import Image

from modules.compositor.src.capabilities_photoshop_ui import (
    CapabilitiesPhotoshopUI,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)

_OUTPUT = (1080, 1920)
_DOC_RECT = CanvasRect(60, 180, 960, 1680)

_MANIFEST_LAYERS = [
    {
        "id": "layer_0_0",
        "name": "mockup only hoodie",
        "animation_type": "none",
        "visible_range": [0, 285],
    },
    {
        "id": "layer_0_1",
        "name": "design left",
        "animation_type": "brush",
        "visible_range": [0, 90],
    },
    {
        "id": "layer_0_2",
        "name": "design right",
        "animation_type": "brush",
        "visible_range": [90, 180],
    },
    {
        "id": "layer_0_3",
        "name": "design center",
        "animation_type": "drag",
        "visible_range": [180, 285],
    },
]

_LAYER_IMAGES = {
    "mockup only hoodie": (
        (145, 80, 1399, 1378),
        Image.new("RGBA", (1254, 1298), (200, 180, 50, 255)),
    ),
    "design left": (
        (160, 756, 290, 1040),
        Image.new("RGBA", (130, 284), (255, 0, 0, 255)),
    ),
    "design right": (
        (1244, 764, 1389, 1039),
        Image.new("RGBA", (145, 275), (255, 0, 0, 255)),
    ),
    "design center": (
        (406, 482, 1152, 1156),
        Image.new("RGBA", (746, 674), (0, 255, 0, 255)),
    ),
}


def test_bench_generate_photoshop_ui_frame(benchmark):
    """Benchmark full Photoshop UI shell frame generation (header, sidebars, layers panel)."""
    photoshop_ui = CapabilitiesPhotoshopUI()
    benchmark(
        photoshop_ui.generate_photoshop_ui,
        layers=_MANIFEST_LAYERS,
        layer_images=_LAYER_IMAGES,
        frame_index=120,
        output_size=_OUTPUT,
        document_rect=_DOC_RECT,
        total_frames=285,
    )
