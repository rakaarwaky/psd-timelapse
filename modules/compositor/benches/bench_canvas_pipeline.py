"""Benchmark pure-math compositor capabilities (headless, no GPU)."""


from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)

_OUTPUT = (1080, 1920)
_SCENE = (1500, 1500)
_ORIGIN = (60, 210)


def test_bench_build_canvas_mapping(benchmark):
    benchmark(
        CapabilitiesCanvasMapping().build_canvas_mapping,
        _OUTPUT,
        _SCENE,
        _ORIGIN,
    )


def test_bench_project_frame_empty_planes(benchmark):
    """Camera projection cost with no visible planes (assembly overhead)."""
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN
    )
    frame = benchmark(
        CapabilitiesCameraProjection().project_frame,
        mapping,
        None,
        None,
        [],
        0,
        _OUTPUT,
        {},
    )
    del frame
