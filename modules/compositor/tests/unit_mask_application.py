"""Mask application in scene layer construction.

Pins the PR3 wiring between the compositor's scene-layer builders and the
renderer's pixel-resolution path: the mask marker carried by the manifest
becomes a concrete filesystem path under the scene texture directory, and
a missing sidecar degrades to "no mask" instead of raising.
"""

from pathlib import Path

from PIL import Image

from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.renderer.src.taxonomy_renderer_vo import apply_mask_and_opacity


def _layer(
    image: Image.Image,
    opacity: float = 1.0,
    blend_mode: str = "normal",
    mask_texture_path: str | None = None,
) -> SceneLayer:
    """Build one minimal scene plane carrying a mask marker."""
    return SceneLayer(
        layer_id="layer_0_0",
        name="Plane",
        kind=SceneLayerKind.DESIGN,
        texture_path="",
        transform=SceneTransform(),
        opacity=opacity,
        blend_mode=blend_mode,
        mask_texture_path=mask_texture_path,
        visible=True,
        image_data=image,
    )


def test_map_layers_resolves_mask_marker_and_carries_blend_mode(
    tmp_path: Path,
) -> None:
    """The manifest's relative marker lands under the scene texture dir."""
    (tmp_path / "layer_0_1-mask.png").parent.mkdir(parents=True, exist_ok=True)
    Image.new("L", (4, 4), 255).save(tmp_path / "layer_0_1-mask.png")
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 255))
    fx_image = Image.new("RGBA", (4, 4), (0, 255, 0, 255))
    layers = {
        "layer_0_0": ((0, 0, 4, 4), image),
        "layer_0_1": ((0, 0, 4, 4), fx_image),
    }
    manifest = [
        {
            "id": "layer_0_0",
            "name": "mockup only hoodie",
            "animation_type": "none",
            "blend_mode": "multiply",
        },
        {
            "id": "layer_0_1",
            "name": "hoodie fx",
            "animation_type": "none",
            "blend_mode": "screen",
            "mask_texture_path": "layer_0_1-mask.png",
        },
    ]

    design_mockup_layers = CapabilitiesDesignMockup().map_layers(
        layers, manifest, (4, 4), tmp_path, (0, 0)
    )

    by_id = {layer.layer_id: layer for layer in design_mockup_layers}
    assert by_id["layer_0_0"].blend_mode == "multiply"
    assert by_id["layer_0_0"].mask_texture_path is None
    assert by_id["layer_0_1"].blend_mode == "screen"
    assert by_id["layer_0_1"].mask_texture_path == str(tmp_path / "layer_0_1-mask.png")


def test_apply_mask_and_opacity_composites_min_alpha(tmp_path: Path) -> None:
    """A present sidecar mask clamps alpha to min(layer, mask)."""
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 255))
    mask = Image.new("L", (4, 4), 0)
    mask_path = tmp_path / "mask.png"
    mask.save(mask_path)

    result = apply_mask_and_opacity(
        image.copy(), _layer(image, mask_texture_path=str(mask_path))
    )

    assert result.getpixel((0, 0))[3] == 0
    assert result.getpixel((0, 0))[:3] == (255, 0, 0)


def test_apply_mask_and_opacity_mask_clamps_before_opacity(tmp_path: Path) -> None:
    """The spec order is min(layer_alpha, mask) * opacity, not (layer*opacity) min mask.

    layer alpha=200, mask=100, opacity=0.5:
      correct  -> min(200, 100) * 0.5 = 50
      wrong    -> min(round(200*0.5), 100) = min(100, 100) = 100
    The test is red-capable against the wrong order (50 != 100). The opacity
    LUT is applied to the alpha channel only, so the RGB channels are
    preserved and the assertion isolates the min()-then-opacity ordering.
    """
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 200))
    mask = Image.new("L", (4, 4), 100)
    mask_path = tmp_path / "mask-order.png"
    mask.save(mask_path)

    result = apply_mask_and_opacity(
        image.copy(), _layer(image, opacity=0.5, mask_texture_path=str(mask_path))
    )

    pixel = result.getpixel((0, 0))
    # min(200,100)=100, then opacity LUT round(100*0.5)=50 on alpha.
    assert pixel[3] == 50
    # RGB channels are untouched by the mask composite or the opacity LUT.
    assert pixel[0] == 255
    assert pixel[1] == 0
    assert pixel[2] == 0


def test_apply_mask_and_opacity_degrades_on_missing_mask(
    tmp_path: Path,
) -> None:
    """A dangling marker must not raise; the layer passes through unchanged."""
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 128))
    missing = tmp_path / "absent-mask.png"
    layer = _layer(image, mask_texture_path=str(missing))

    result = apply_mask_and_opacity(image.copy(), layer)

    assert result.getpixel((0, 0)) == (255, 0, 0, 128)


def test_apply_mask_and_opacity_none_mask_leaves_alpha_untouched() -> None:
    """mask_texture_path=None is the "no mask" pass-through."""
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 128))

    result = apply_mask_and_opacity(image.copy(), _layer(image))

    assert result.getpixel((0, 0)) == (255, 0, 0, 128)


def test_map_layers_explicit_null_blend_mode_falls_back_to_normal(
    tmp_path: Path,
) -> None:
    """An explicit null blend_mode in the manifest yields 'normal', not 'None'."""
    image = Image.new("RGBA", (4, 4), (255, 0, 0, 255))
    layers = {"layer_0_0": ((0, 0, 4, 4), image)}
    manifest = [
        {
            "id": "layer_0_0",
            "name": "plaque",
            "animation_type": "none",
            "blend_mode": None,
        },
    ]

    design_mockup_layers = CapabilitiesDesignMockup().map_layers(
        layers, manifest, (4, 4), tmp_path, (0, 0)
    )

    by_id = {layer.layer_id: layer for layer in design_mockup_layers}
    assert by_id["layer_0_0"].blend_mode == "normal"
    assert by_id["layer_0_0"].blend_mode != "None"
