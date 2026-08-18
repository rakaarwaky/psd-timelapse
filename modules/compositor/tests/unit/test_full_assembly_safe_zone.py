import json
from pathlib import Path

from psd_tools import PSDImage

from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_photoshop_ui import (
    photoshop_document_rect,
    photoshop_safe_area_geometry,
)


FIXTURE_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")


def load_fixture_layers() -> dict[str, tuple[tuple[int, int, int, int], object]]:
    """Load PSD layers as test input without importing a debug runner."""
    psd = PSDImage.open(FIXTURE_PSD)
    layers: dict[str, tuple[tuple[int, int, int, int], object]] = {}
    for layer in psd:
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        name = str(layer.name).split("\x00", 1)[0]
        layers[name] = (tuple(int(value) for value in layer.bbox), image.convert("RGBA"))
    return layers


def test_adaptive_safe_zone_contains_design_mockup_silhouette() -> None:
    layer_images = load_fixture_layers()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))["layers"]
    output_size = (1080, 1920)
    document_rect = photoshop_document_rect(output_size)
    geometry = photoshop_safe_area_geometry(output_size)

    transform = DesignMockupBuilder.adaptive_safe_zone_transform(
        output_size,
        document_rect,
        layer_images,
        manifest,
        geometry["document_safe"],
        geometry["document_viewport"],
    )

    assert document_rect[0] < transform.safe_rect[0] < transform.safe_rect[2] < document_rect[2]
    assert document_rect[1] < transform.safe_rect[1] < transform.safe_rect[3] < document_rect[3]
    assert transform.pixels_per_scene > 0.0
    assert transform.source_bounds[2] > transform.source_bounds[0]
    assert transform.source_bounds[3] > transform.source_bounds[1]


def test_interaction_ui_uses_shared_safe_zone_transform() -> None:
    from modules.compositor.src.capabilities_canvas_mapping import ScreenSpaceTransform
    from modules.compositor.src.capabilities_interaction_ui import SceneInteractionOverlayBuilder

    transform = ScreenSpaceTransform.from_source_bounds(
        (100.0, 200.0, 900.0, 1200.0),
        (180.0, 300.0, 900.0, 1200.0),
    )
    native_point = (500.0, 700.0)

    expected = transform.native_to_output(native_point)
    actual = SceneInteractionOverlayBuilder._to_output(
        native_point,
        (1080, 1920),
        (100, 200, 980, 1400),
        (800, 1000),
        (100, 200),
        transform,
    )

    assert actual == expected
