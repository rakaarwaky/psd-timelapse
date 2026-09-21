"""Regression test: surface cache key is one canonical, collision-correct form.

The key names the pixels a cached surface certifies: an inline image is keyed
by a digest of its content (identity is not a key — CPython reuses freed
addresses and PIL images are mutable), anything else falls through to the
texture path exactly like ``resolve_layer_pixels`` does, and opacity and the
mask path join because both are baked into the resolved pixels.
"""

from pathlib import Path

from PIL import Image

from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    invalidate_digest_cache,
    surface_cache_key,
)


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


def test_inline_image_key_digests_content_not_identity() -> None:
    key = surface_cache_key(_layer(Image.new("RGBA", (4, 4), (0, 0, 0, 255)), ""))

    assert key is not None
    assert key.startswith("L1|sha:")
    assert key.endswith("|1.0|-")


def test_identical_inline_content_shares_one_key() -> None:
    first = surface_cache_key(_layer(Image.new("RGBA", (4, 4), (7, 7, 7, 255)), ""))
    second = surface_cache_key(_layer(Image.new("RGBA", (4, 4), (7, 7, 7, 255)), ""))

    assert first is not None and second is not None
    assert first == second


def test_edited_inline_image_yields_a_new_key() -> None:
    """A timelapse step editing pixels across frames must not hit the old surface.

    The digest is memoised within one frame (an image is rebound ~46 times
    there and hashing 8MB per bind was 57% of render wall-clock), and
    ``invalidate_digest_cache`` drops the memo at every frame boundary so the
    edit is visible on the next frame.
    """
    image = Image.new("RGBA", (4, 4), (7, 7, 7, 255))
    before = surface_cache_key(_layer(image, ""))
    image.putpixel((0, 0), (9, 9, 9, 255))
    invalidate_digest_cache()
    after = surface_cache_key(_layer(image, ""))

    assert before is not None and after is not None
    assert before != after


def test_digest_is_memoised_within_a_frame() -> None:
    """Rebinding one image inside a frame must not re-hash its pixels."""
    image = Image.new("RGBA", (4, 4), (7, 7, 7, 255))
    first = surface_cache_key(_layer(image, ""))
    second = surface_cache_key(_layer(image, ""))

    assert first is not None and second is not None
    assert first == second


def test_same_bytes_different_shape_yields_different_keys() -> None:
    """The digest binds mode and size, so reshaped pixels cannot alias."""
    wide = surface_cache_key(_layer(Image.new("RGBA", (4, 1), (7, 7, 7, 255)), ""))
    tall = surface_cache_key(_layer(Image.new("RGBA", (2, 2), (7, 7, 7, 255)), ""))

    assert wide is not None and tall is not None
    assert wide != tall


def test_inline_image_wins_over_path_in_the_key() -> None:
    """The key mirrors resolve_layer_pixels: inline pixels beat the path."""
    key = surface_cache_key(
        _layer(Image.new("RGBA", (4, 4), (0, 0, 0, 255)), "p/x.png")
    )

    assert key is not None
    assert key.startswith("L1|sha:")


def test_non_image_inline_data_falls_back_to_the_path_key() -> None:
    marker = object()
    key = surface_cache_key(_layer(marker, "path.png"))

    assert key == "L1|path:path.png|1.0|-"


def test_non_image_inline_data_without_path_is_uncached() -> None:
    assert surface_cache_key(_layer(object(), "")) is None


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
    masked = surface_cache_key(_layer(None, "p/x.png", mask_texture_path="p/mask.png"))

    assert masked == "L1|path:p/x.png|1.0|p/mask.png"
    assert unmasked != masked


def test_no_cacheable_source_yields_none() -> None:
    assert surface_cache_key(_layer(None, "")) is None


def test_surface_manager_resolves_same_key_as_shared_helper(
    tmp_path: Path,
) -> None:
    image_path = tmp_path / "tex.png"
    Image.new("RGBA", (4, 4), (0, 0, 0, 255)).save(image_path)
    layer = _layer(None, str(image_path))
    manager = CapabilitiesSurfaceManager()
    handle = manager.surface_handle(layer)
    assert handle.key == surface_cache_key(layer)
