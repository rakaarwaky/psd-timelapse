from pathlib import Path

from psd_tools import PSDImage

from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.capabilities_interaction_ui import CapabilitiesInteractionUI
from modules.compositor.src.taxonomy_compositor_vo import (
    InteractionFrameContext,
    ScreenSpaceTransform,
)
from modules.compositor.src.utility_photoshop_geometry import (
    photoshop_document_rect,
    photoshop_safe_area_geometry,
)

FIXTURE_PSD = Path("fixtures/sycan-front-shirt.psd")


def load_fixture_layers() -> dict[str, tuple[tuple[int, int, int, int], object]]:
    """Load PSD layers as test input without importing a debug runner."""
    psd = PSDImage.open(FIXTURE_PSD)
    layers: dict[str, tuple[tuple[int, int, int, int], object]] = {}
    for index, layer in enumerate(psd):
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        layer_id = (
            str(layer.layer_id)
            if isinstance(layer.layer_id, int) and layer.layer_id >= 0
            else f"layer_0_{index}"
        )
        bbox = (
            int(layer.bbox[0]),
            int(layer.bbox[1]),
            int(layer.bbox[2]),
            int(layer.bbox[3]),
        )
        layers[layer_id] = (bbox, image.convert("RGBA"))
    return layers


def test_adaptive_safe_zone_contains_design_mockup_silhouette() -> None:
    layer_images = load_fixture_layers()
    assert layer_images
    first_layer_id = next(iter(layer_images))
    manifest = [{"id": first_layer_id, "name": "fixture", "animation_type": "none"}]
    output_size = (1080, 1920)
    document_rect = photoshop_document_rect(output_size)
    geometry = photoshop_safe_area_geometry(output_size)

    transform = CapabilitiesDesignMockup().adaptive_safe_zone_transform(
        output_size,
        document_rect,
        layer_images,
        manifest,
        geometry["document_safe"],
        geometry["document_viewport"],
    )

    assert (
        document_rect[0]
        < transform.safe_rect[0]
        < transform.safe_rect[2]
        < document_rect[2]
    )
    assert (
        document_rect[1]
        < transform.safe_rect[1]
        < transform.safe_rect[3]
        < document_rect[3]
    )
    assert transform.pixels_per_scene > 0.0
    assert transform.source_bounds[2] > transform.source_bounds[0]
    assert transform.source_bounds[3] > transform.source_bounds[1]


def test_interaction_ui_uses_shared_safe_zone_transform() -> None:
    transform = ScreenSpaceTransform.from_source_bounds(
        (100.0, 200.0, 900.0, 1200.0),
        (180.0, 300.0, 900.0, 1200.0),
    )
    native_point = (500.0, 700.0)

    expected = transform.native_to_output(native_point)
    context = InteractionFrameContext(
        output_size=(1080, 1920),
        scene_size=(800, 1000),
        scene_origin=(100, 200),
        document_rect=(100, 200, 980, 1400),
        texture_dir=Path("."),
        layer_images={},
        manifest_layers=[],
        animator_layers={},
        screen_transform=transform,
    )
    actual = CapabilitiesInteractionUI()._static_to_output(native_point, context)

    assert actual == expected
