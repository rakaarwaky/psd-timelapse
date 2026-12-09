"""Benchmark suite for Camera Projection capability operations."""

from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)

_OUTPUT = (1080, 1920)
_SCENE = (1500, 1500)
_ORIGIN = (60, 210)
_DOC_RECT = CanvasRect(60, 180, 960, 1680)


def test_bench_camera_projection_anchoring_and_scaling(benchmark):
    """Benchmark world anchor and full frame scale calculations."""
    cam = CapabilitiesCameraProjection()
    mapping_cap = CapabilitiesCanvasMapping()
    mapping = mapping_cap.build_canvas_mapping(_OUTPUT, _SCENE, _ORIGIN, _DOC_RECT)
    camera_state = CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3())

    def _run():
        a = cam.world_anchor_for_output_point(
            _OUTPUT, (540.0, 960.0), camera_state, 10.0
        )
        s = mapping.safe_zone_world_scale(0.65, camera_state)
        p = cam.plane_scale_for_full_frame(_OUTPUT, camera_state, -200.0)
        return a, s, p

    benchmark(_run)
