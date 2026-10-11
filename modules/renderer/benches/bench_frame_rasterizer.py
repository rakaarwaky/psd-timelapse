"""Benchmark suite for Frame Rasterizer capability operations."""

from PIL import Image

from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.shared.src.renderer.utility_software_rasterizer import (
    render_scene_software,
)

_OUTPUT = (1080, 1920)


def _build_sample_scene_frame(layer_count: int = 5) -> SceneFrame:
    camera = CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3())
    layers = []
    for i in range(layer_count):
        img = Image.new("RGBA", (800, 800), (50 * i, 100, 200 - 30 * i, 200))
        layer = SceneLayer(
            layer_id=f"layer_{i}",
            name=f"Layer {i}",
            kind=SceneLayerKind.DESIGN if i > 0 else SceneLayerKind.MOCKUP,
            texture_path="",
            image_data=img,
            transform=SceneTransform(
                position=Vector3(x=float(i * 10 - 20), y=float(i * 5), z=float(i * 10)),
                scale=Scale3(1.0, 1.0, 1.0),
            ),
            visible=True,
        )
        layers.append(layer)

    return SceneFrame(
        layers=tuple(layers),
        camera=camera,
        output_size=_OUTPUT,
        frame_index=0,
    )


def test_bench_frame_rasterizer_software_pass(benchmark):
    """Benchmark full software raster pass of 5 composite planes to raw RGBA."""
    rasterizer = CapabilitiesFrameRasterizer(render_fn=render_scene_software)
    scene_frame = _build_sample_scene_frame(5)

    benchmark(rasterizer.rasterize, scene_frame)
