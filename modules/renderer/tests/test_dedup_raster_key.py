"""Regression test: surface cache key is deduplicated to one canonical source."""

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


def _layer(image_data: object | None, texture_path: str) -> SceneLayer:
    return SceneLayer(
        layer_id="L1",
        name="Layer",
        kind=SceneLayerKind.DESIGN,
        texture_path=texture_path,
        transform=SceneTransform(),
        image_data=image_data,
    )


def test_inline_image_key_includes_id_and_layer() -> None:
    img = object()
    key = surface_cache_key(_layer(img, "path.png"))
    assert key == f"L1_{id(img)}"


def test_texture_path_key_without_image_data() -> None:
    assert surface_cache_key(_layer(None, "p/x.png")) == "L1_p/x.png"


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
