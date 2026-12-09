"""Benchmark suite for Canvas Mapping capability operations and coordinate transformations."""

from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)

_OUTPUT = (1080, 1920)
_SCENE = (1500, 1500)
_ORIGIN = (60, 210)
_DOC_RECT = CanvasRect(60, 180, 960, 1680)


def test_bench_build_canvas_mapping(benchmark):
    """Benchmark build_canvas_mapping calculation."""
    mapping_cap = CapabilitiesCanvasMapping()
    benchmark(
        mapping_cap.build_canvas_mapping,
        _OUTPUT,
        _SCENE,
        _ORIGIN,
        _DOC_RECT,
    )


def test_bench_canvas_mapping_coordinate_conversions(benchmark):
    """Benchmark coordinate conversion methods."""
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT,
        _SCENE,
        _ORIGIN,
        _DOC_RECT,
    )

    def _run_conversions():
        w = mapping.scene_to_world((750.0, 750.0))
        o = mapping.scene_to_output((750.0, 750.0))
        s = mapping.output_to_scene((540.0, 960.0))
        c = mapping.clip_bounds_world()
        return w, o, s, c

    benchmark(_run_conversions)
