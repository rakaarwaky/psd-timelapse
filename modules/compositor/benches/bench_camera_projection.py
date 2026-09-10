"""Benchmark suite for Camera Projection capability operations."""

from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasRect,
    Scale3,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)

_OUTPUT = (1080, 1920)
_SCENE = (1500, 1500)
_ORIGIN = (60, 210)
_DOC_RECT = CanvasRect(60, 180, 960, 1680)


def _sample_scene_layers(count: int = 5) -> list[SceneLayer]:
    return [
        SceneLayer(
            layer_id=f"layer_{i}",
            name=f"Layer {i}",
            kind=SceneLayerKind.DESIGN if i > 0 else SceneLayerKind.MOCKUP,
            texture_path=f"bench/mock_tex_{i}.png",
            transform=SceneTransform(
                position=Vector3(x=float(i * 10), y=float(i * 5), z=float(i * 10)),
                scale=Scale3(1.0, 1.0, 1.0),
            ),
            visible=True,
        )
        for i in range(count)
    ]


def test_bench_project_frame_empty_planes(benchmark):
    """Benchmark camera projection overhead with empty scene."""
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN, _DOC_RECT
    )
    cam = CapabilitiesCameraProjection()
    benchmark(
        cam.project_frame,
        mapping,
        None,
        None,
        [],
        0,
        _OUTPUT,
        {},
    )


def test_bench_project_frame_multi_layer(benchmark):
    """Benchmark camera projection with 5 independent scene layers."""
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN, _DOC_RECT
    )
    layers = _sample_scene_layers(5)
    cam = CapabilitiesCameraProjection()
    benchmark(
        cam.project_frame,
        mapping,
        None,
        None,
        layers,
        10,
        _OUTPUT,
        {},
    )


def test_bench_camera_projection_anchoring_and_scaling(benchmark):
    """Benchmark world anchor and full frame scale calculations."""
    cam = CapabilitiesCameraProjection()
    mapping_cap = CapabilitiesCanvasMapping()
    mapping = mapping_cap.build_canvas_mapping(_OUTPUT, _SCENE, _ORIGIN, _DOC_RECT)
    camera_state = CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3())

    def _run():
        a = cam.world_anchor_for_output_point(_OUTPUT, (540.0, 960.0), camera_state, 10.0)
        s = mapping.safe_zone_world_scale(0.65, camera_state)
        p = cam.plane_scale_for_full_frame(_OUTPUT, camera_state, -200.0)
        return a, s, p

    benchmark(_run)

