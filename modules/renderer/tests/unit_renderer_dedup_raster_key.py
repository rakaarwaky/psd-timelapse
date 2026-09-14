"""Regression test: surface cache key is one canonical, collision-correct form.

Opacity and the mask path are part of the key because both are baked into the
resolved pixels, so two layers sharing a texture can never read each other's
cached surface.
"""

from pathlib import Path

from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import surface_cache_key


def _layer(
    image_data: object | None,
    texture_path: str,
    opacity: float = 1.0,
    mask_texture_path: str | None = None,
) -> SceneLayer:
    return SceneLayer(
        layer_id="L1",
        name="Layer",
        kind=SceneLayerKind.DESIGN,
        texture_path=texture_path,
        transform=SceneTransform(),
        image_data=image_data,
        opacity=opacity,
        mask_texture_path=mask_texture_path,
    )


def test_inline_image_key_includes_id_opacity_and_mask() -> None:
    img = object()
    key = surface_cache_key(_layer(img, "path.png"))
    assert key == f"L1|id:{id(img)}|1.0|-"


def test_texture_path_key_without_image_data() -> None:
    assert surface_cache_key(_layer(None, "p/x.png")) == "L1|path:p/x.png|1.0|-"


def test_same_texture_path_different_opacity_yields_different_keys() -> None:
    opaque = surface_cache_key(_layer(None, "p/x.png"))
    faded = surface_cache_key(_layer(None, "p/x.png", opacity=0.5))

    assert opaque == "L1|path:p/x.png|1.0|-"
    assert faded == "L1|path:p/x.png|0.5|-"
    assert opaque != faded


def test_same_texture_path_with_mask_yields_different_key() -> None:
    unmasked = surface_cache_key(_layer(None, "p/x.png"))
    masked = surface_cache_key(
        _layer(None, "p/x.png", mask_texture_path="p/mask.png")
    )

    assert masked == "L1|path:p/x.png|1.0|p/mask.png"
    assert unmasked != masked


def test_no_cacheable_source_yields_none() -> None:
    assert surface_cache_key(_layer(None, "")) is None


def test_surface_manager_resolves_same_key_as_shared_helper(
    tmp_path: Path,
) -> None:
    image_path = tmp_path / "tex.png"
    from PIL import Image

    Image.new("RGBA", (4, 4), (0, 0, 0, 255)).save(image_path)
    layer = _layer(None, str(image_path))
    manager = CapabilitiesSurfaceManager()
    handle = manager.surface_handle(layer)
    assert handle.key == surface_cache_key(layer)
