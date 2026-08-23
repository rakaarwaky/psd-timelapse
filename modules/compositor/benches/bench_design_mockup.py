"""Benchmark suite for Design Mockup capability operations."""

from PIL import Image

from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.capabilities_design_mockup import (
    CapabilitiesDesignMockup,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasRect,
    ScreenSpaceTransform,
    Vector3,
)
from modules.shared.src.compositor.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)

_OUTPUT = (1080, 1920)
_SCENE = (1254, 1298)
_ORIGIN = (145, 80)
_DOC_RECT = (60, 180, 960, 1680)

_MANIFEST_LAYERS = [
    {
        "id": "layer_0_0",
        "name": "mockup only hoodie",
        "animation_type": "none",
        "visible_range": [0, 285],
        "bounds": {"x": 145.0, "y": 80.0, "width": 1254.0, "height": 1298.0},
    },
    {
        "id": "layer_0_1",
        "name": "design left",
        "animation_type": "brush",
        "motion": "vertical",
        "source_direction": "top",
        "visible_range": [0, 90],
        "bounds": {"x": 160.0, "y": 756.0, "width": 130.0, "height": 284.0},
    },
    {
        "id": "layer_0_3",
        "name": "design center",
        "animation_type": "drag",
        "motion": "vertical",
        "source_direction": "bottom",
        "visible_range": [180, 285],
        "bounds": {"x": 406.0, "y": 482.0, "width": 746.0, "height": 674.0},
    },
]

_ANIMATOR_LAYERS = {
    "layer_0_0": {"motion_keyframes": []},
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
            {"frame": 180 + f, "x": 779.0, "y": 1800.0 - f * 10.0}
            for f in range(106)
        ],
        "motion_keyframes": [
            {"frame": 180 + f, "x": 779.0, "y": 1800.0 - f * 10.0, "opacity": 1.0}
            for f in range(106)
        ],
    },
}

_LAYER_IMAGES = {
    "mockup only hoodie": ((145, 80, 1399, 1378), Image.new("RGBA", (1254, 1298), (200, 180, 50, 255))),
    "design left": ((160, 756, 290, 1040), Image.new("RGBA", (130, 284), (255, 0, 0, 255))),
    "design center": ((406, 482, 1152, 1156), Image.new("RGBA", (746, 674), (0, 255, 0, 255))),
}

_SCREEN_TRANSFORM = ScreenSpaceTransform.from_source_bounds(
    (145, 80, 1399, 1378), _DOC_RECT, fit_factor=0.92
)


def test_bench_infer_scene_space(benchmark):
    """Benchmark infer_scene_space from layer bounding boxes."""
    canvas_mapping = CapabilitiesCanvasMapping()
    camera_projection = CapabilitiesCameraProjection()
    design_mockup = CapabilitiesDesignMockup(canvas_mapping, camera_projection)
    benchmark(design_mockup.infer_scene_space, _LAYER_IMAGES)


def test_bench_map_layers_base(benchmark, tmp_path):
    """Benchmark initial 2.5D plane extraction and texture writing."""
    canvas_mapping = CapabilitiesCanvasMapping()
    camera_projection = CapabilitiesCameraProjection()
    design_mockup = CapabilitiesDesignMockup(canvas_mapping, camera_projection)
    tex_dir = tmp_path / "base_textures"

    benchmark(
        design_mockup.map_layers,
        layer_images=_LAYER_IMAGES,
        manifest_layers=_MANIFEST_LAYERS,
        canvas_size=_SCENE,
        texture_dir=tex_dir,
        scene_origin=_ORIGIN,
    )


def test_bench_generate_design_mockup_frame(benchmark, tmp_path):
    """Benchmark per-frame design mockup generation (motion, reveal, clip, camera anchor)."""
    canvas_mapping = CapabilitiesCanvasMapping()
    camera_projection = CapabilitiesCameraProjection()
    design_mockup = CapabilitiesDesignMockup(canvas_mapping, camera_projection)
    tex_dir = tmp_path / "frame_textures"
    base_layers = design_mockup.map_layers(
        _LAYER_IMAGES, _MANIFEST_LAYERS, _SCENE, tex_dir, _ORIGIN
    )
    neutral_camera = CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3())
    frame_mapping = canvas_mapping.build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN, CanvasRect(*_DOC_RECT)
    )

    frame_request = DesignMockupFrameRequest(
        base_layers=base_layers,
        layer_images=_LAYER_IMAGES,
        manifest_layers=_MANIFEST_LAYERS,
        animator_layers=_ANIMATOR_LAYERS,
        frame_index=45,
        canvas_size=_SCENE,
        texture_dir=tex_dir,
        scene_origin=_ORIGIN,
        screen_transform=_SCREEN_TRANSFORM,
        camera_state=neutral_camera,
        output_size=_OUTPUT,
        mapping=frame_mapping,
    )

    benchmark(design_mockup.generate_design_mockup, frame_request)

