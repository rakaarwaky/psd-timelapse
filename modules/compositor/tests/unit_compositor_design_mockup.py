"""Tests for PSD layer to 2.5D scene mapping."""

import sys
from collections import OrderedDict
from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.utility_brush_reveal import (
    SilhouetteAlphaCache,
    clip_brush_to_silhouette,
)
from modules.shared.src.taxonomy_compositor_vo import SceneLayerKind


def _builder() -> CapabilitiesDesignMockup:
    """Create the capability."""
    return CapabilitiesDesignMockup()


def test_mapper_preserves_manifest_order_and_native_centers(tmp_path: Path) -> None:
    source = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    mockup = Image.new("RGBA", (200, 300), (80, 80, 80, 255))
    layers = {
        "mockup only hoodie": ((0, 0, 200, 300), mockup),
        "design center": ((80, 100, 120, 140), source),
    }
    manifest = [
        {"id": "layer_0_0", "name": "mockup only hoodie", "animation_type": "none"},
        {"id": "layer_0_3", "name": "design center", "animation_type": "drag"},
    ]

    design_mockup_layers = _builder().map_layers(
        layers,
        manifest,
        (200, 300),
        tmp_path,
        (0, 0),
    )

    assert [layer.layer_id for layer in design_mockup_layers] == [
        "layer_0_0",
        "layer_0_3",
    ]
    assert design_mockup_layers[0].kind is SceneLayerKind.MOCKUP
    assert design_mockup_layers[1].kind is SceneLayerKind.DESIGN
    assert design_mockup_layers[1].transform.position.x == 0.0
    assert design_mockup_layers[1].transform.position.y == 30.0
    assert (
        design_mockup_layers[0].transform.position.z
        < design_mockup_layers[1].transform.position.z
    )
    assert design_mockup_layers[1].image_data is not None


def test_mapper_writes_base_texture_png_to_disk(tmp_path: Path) -> None:
    """A base layer's texture is owned on disk, not only in the LRU store.

    The texture store evicts under memory pressure (TEXTURE_STORE_LIMIT /
    TEXTURE_STORE_MAX_BYTES), and the renderer's path fallback re-reads the
    PNG when a layer is evicted; an evicted layer with no file on disk
    degrades to a blank frame (the layer_*.png decode failures).
    """
    source = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    layers = {"design center": ((80, 100, 120, 140), source)}
    manifest = [{"id": "layer_0_3", "name": "design center", "animation_type": "drag"}]

    design_mockup_layers = _builder().map_layers(
        layers,
        manifest,
        (200, 300),
        tmp_path,
        (0, 0),
    )

    assert Path(design_mockup_layers[0].texture_path).is_file()
    assert Path(design_mockup_layers[0].texture_path).parent == tmp_path
    reloaded = Image.open(design_mockup_layers[0].texture_path)
    assert reloaded.size == (40, 20)
    assert reloaded.getpixel((0, 0)) == (255, 0, 0, 255)


def test_infer_scene_space_uses_native_bounds() -> None:
    builder = _builder()
    layers = {
        "back": ((-20, 10, 80, 110), object()),
        "front": ((40, -30, 160, 90), object()),
    }

    size, origin = builder.infer_scene_space(layers)

    assert size == (180, 140)
    assert origin == (-20, -30)

    with pytest.raises(ValueError, match="without extracted layers"):
        builder.infer_scene_space({})


def test_reveal_and_silhouette_caches_belong_to_the_instance() -> None:
    """X-M1: neither cache may be shared process-global state.

    A module-level cache outlives one render run and is visible to every other
    container in the process, so a second run evicts — and is served by — the
    first run's rasters. The capability now owns both per instance.
    """
    module = sys.modules[CapabilitiesDesignMockup.__module__]
    assert not hasattr(module, "_REVEAL_CACHE")

    first = _builder()
    second = _builder()
    assert first._reveal_cache is not second._reveal_cache
    assert first._silhouette_cache is not second._silhouette_cache

    first._reveal_cache[("layer", 0.5, 0.5, (0, 0))] = Image.new("RGBA", (2, 2))
    assert not second._reveal_cache


def test_silhouette_alpha_cache_pins_its_source_image() -> None:
    """An ``id()`` key is only sound while the object behind it stays alive."""
    cache: SilhouetteAlphaCache = OrderedDict()
    silhouette = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    silhouette.putalpha(Image.new("L", (8, 8), 255))
    artwork = Image.new("RGBA", (8, 8), (255, 0, 0, 255))
    layer: tuple[tuple[int, int, int, int], object] = ((0, 0, 8, 8), silhouette)

    clipped = clip_brush_to_silhouette(
        artwork, (0, 0), layer, 1.0, "vertical", "top", cache
    )
    pinned_source, alpha = cache[id(silhouette)]

    assert pinned_source is silhouette
    assert clipped.getpixel((0, 0)) == (255, 0, 0, 255)

    clip_brush_to_silhouette(artwork, (0, 0), layer, 1.0, "vertical", "top", cache)
    assert cache[id(silhouette)][1] is alpha
