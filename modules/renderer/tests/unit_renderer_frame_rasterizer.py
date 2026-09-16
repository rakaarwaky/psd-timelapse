"""Golden tests for the independent software frame rasterizer."""

from pathlib import Path

from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)


def _scene(tmp_path: Path, camera_x: float = 0.0) -> SceneFrame:
    canvas_path = tmp_path / "canvas.png"
    design_path = tmp_path / "design.png"

    from PIL import Image

    Image.new("RGBA", (180, 120), (20, 30, 40, 255)).save(canvas_path)
    Image.new("RGBA", (90, 60), (230, 180, 20, 240)).save(design_path)
    return SceneFrame(
        layers=(
            SceneLayer(
                "canvas",
                "Photoshop Canvas",
                SceneLayerKind.CANVAS,
                str(canvas_path),
                SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
            ),
            SceneLayer(
                "design",
                "Design Center",
                SceneLayerKind.DESIGN,
                str(design_path),
                SceneTransform(position=Vector3(30.0, 20.0, 80.0)),
            ),
        ),
        camera=CameraState(
            position=Vector3(camera_x, 0.0, 600.0),
            target=Vector3(camera_x, 0.0, 0.0),
        ),
        output_size=(320, 240),
        frame_index=0,
    )


def _nontransparent_bbox(
    data: bytes, width: int, height: int
) -> tuple[int, int, int, int]:

    from PIL import Image

    image = Image.frombytes("RGBA", (width, height), data)
    alpha = image.getchannel("A")
    bbox = alpha.getbbox()
    assert bbox is not None
    return bbox


def test_scene_renderer_composites_independent_depth_layers(tmp_path: Path) -> None:
    capability = CapabilitiesFrameRasterizer()
    frame = capability.rasterize(_scene(tmp_path))

    assert frame.width == 320
    assert frame.height == 240
    assert frame.frame_index == 0
    assert len(frame.data) == 320 * 240 * 4
    bbox = _nontransparent_bbox(frame.data, frame.width, frame.height)
    assert bbox[0] < bbox[2]
    assert bbox[1] < bbox[3]


def test_camera_translation_projects_the_complete_scene(tmp_path: Path) -> None:
    capability = CapabilitiesFrameRasterizer()
    base = capability.rasterize(_scene(tmp_path, camera_x=0.0))
    shifted = capability.rasterize(_scene(tmp_path, camera_x=100.0))

    base_bbox = _nontransparent_bbox(base.data, base.width, base.height)
    shifted_bbox = _nontransparent_bbox(shifted.data, shifted.width, shifted.height)
    assert base_bbox != shifted_bbox
    assert base.data != shifted.data
