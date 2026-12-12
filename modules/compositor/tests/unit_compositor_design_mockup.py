"""Tests for PSD layer to 2.5D scene mapping."""

import sys
from collections import OrderedDict
from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayerKind,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    RootLayerRecord,
)
from modules.compositor.src.utility_brush_reveal import (
    SilhouetteAlphaCache,
    clip_brush_to_silhouette,
)


def _builder() -> CapabilitiesDesignMockup:
    """Create the capability."""
    return CapabilitiesDesignMockup()


def test_mapper_preserves_manifest_order_and_native_centers(tmp_path: Path) -> None:
    source = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    mockup = Image.new("RGBA", (200, 300), (80, 80, 80, 255))
    layers = {
        "layer_0_0": ((0, 0, 200, 300), mockup),
        "layer_0_3": ((80, 100, 120, 140), source),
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
    # Animated layers snap to the base plane (z=0) so they share the same
    # perspective depth as the artwork — no 2.5D double-image displacement.
    assert design_mockup_layers[1].transform.position.z == 0.0
    assert design_mockup_layers[1].image_data is not None


def test_animated_layers_snap_to_base_plane_z(tmp_path: Path) -> None:
    """Regression: animated brush/drag layers snap to the base plane (z=0).

    Before the fix, animated layers kept their manifest z-index, placing them
    on separate 2.5D depth planes. The per-depth anchor+scale in
    ``generate_design_mockup`` then displaced them relative to the base
    artwork, producing the "double hoodie" spatial artifact. The fix snaps
    all animated layers to the base z-plane so they share the same perspective
    anchor and scale as the artwork.
    """
    base = Image.new("RGBA", (200, 300), (80, 80, 80, 255))
    brush = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    drag = Image.new("RGBA", (40, 20), (0, 255, 0, 255))

    layers = {
        "layer_base": ((0, 0, 200, 300), base),
        "layer_brush": ((80, 100, 120, 140), brush),
        "layer_drag": ((100, 150, 140, 170), drag),
    }
    manifest = [
        {"id": "layer_base", "name": "base mockup", "animation_type": "none"},
        {"id": "layer_brush", "name": "brush reveal", "animation_type": "brush"},
        {"id": "layer_drag", "name": "drag move", "animation_type": "drag"},
    ]

    design_mockup_layers = _builder().map_layers(
        layers,
        manifest,
        (200, 300),
        tmp_path,
        (0, 0),
    )

    by_id = {layer.layer_id: layer for layer in design_mockup_layers}
    # All animated layers must share base plane's z (0.0)
    assert by_id["layer_base"].transform.position.z == 0.0
    assert by_id["layer_brush"].transform.position.z == 0.0
    assert by_id["layer_drag"].transform.position.z == 0.0
    # But animated layers retain DESIGN kind for reveal/clipping contract
    assert by_id["layer_base"].kind is SceneLayerKind.MOCKUP
    assert by_id["layer_brush"].kind is SceneLayerKind.DESIGN
    assert by_id["layer_drag"].kind is SceneLayerKind.DESIGN


def test_mapper_writes_base_texture_png_to_disk(tmp_path: Path) -> None:
    """A base layer's texture is owned on disk, not only in the LRU store.

    The texture store evicts under memory pressure (TEXTURE_STORE_LIMIT /
    TEXTURE_STORE_MAX_BYTES), and the renderer's path fallback re-reads the
    PNG when a layer is evicted; an evicted layer with no file on disk
    degrades to a blank frame (the layer_*.png decode failures).
    """
    source = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    layers = {"layer_0_3": ((80, 100, 120, 140), source)}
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


def test_map_layers_resolves_each_colliding_name_to_its_own_pixels(
    tmp_path: Path,
) -> None:
    """BE-003: a colliding display name must not alias one set of pixels."""
    red = Image.new("RGBA", (8, 8), (255, 0, 0, 255))
    green = Image.new("RGBA", (8, 8), (0, 255, 0, 255))
    layers = {
        "layer_0_1": ((0, 0, 8, 8), red),
        "layer_0_2": ((8, 8, 16, 16), green),
    }
    manifest = [
        {"id": "layer_0_1", "name": "artwork", "animation_type": "none"},
        {"id": "layer_0_2", "name": "artwork", "animation_type": "none"},
    ]
    planes = _builder().map_layers(layers, manifest, (16, 16), tmp_path, (0, 0))
    by_id = {plane.layer_id: plane for plane in planes}
    assert by_id["layer_0_1"].image_data is not None
    assert by_id["layer_0_1"].image_data.getpixel((0, 0)) == (255, 0, 0, 255)
    assert by_id["layer_0_2"].image_data.getpixel((0, 0)) == (0, 255, 0, 255)


def test_hidden_manifest_layer_becomes_an_invisible_plane(tmp_path: Path) -> None:
    """BE-004: a ``visible: false`` layer skips, not raises, scene preparation."""
    image = Image.new("RGBA", (8, 8), (255, 0, 0, 255))
    record = RootLayerRecord(
        layer_id="layer_0_2",
        bbox=(0, 0, 8, 8),
        image=image,
        is_visible=False,
        display_name="hidden",
    )
    layers = {"layer_0_2": ((0, 0, 8, 8), record)}
    manifest = [
        {
            "id": "layer_0_2",
            "name": "hidden",
            "animation_type": "none",
            "visible": False,
        }
    ]
    planes = _builder().map_layers(layers, manifest, (8, 8), tmp_path, (0, 0))
    assert len(planes) == 1
    assert planes[0].layer_id == "layer_0_2"
    assert planes[0].visible is False


def test_sequential_scenes_do_not_serve_stale_reveal(tmp_path: Path) -> None:
    """BE-005/BE-010: one instance, two PSDs with colliding ids and pixels.

    Scene A warms the reveal cache with red pixels; scene B reuses the same
    layer id but with green pixels and must recompute its reveal, never
    serve scene A's cached tile.
    """
    cap = _builder()
    manifest_a = [
        {
            "id": "layer_1",
            "name": "A",
            "animation_type": "brush",
            "visible_range": [0, 100],
        }
    ]
    manifest_b = [
        {
            "id": "layer_1",
            "name": "B",
            "animation_type": "brush",
            "visible_range": [0, 100],
        }
    ]
    red = Image.new("RGBA", (16, 16), (255, 0, 0, 255))
    green = Image.new("RGBA", (16, 16), (0, 255, 0, 255))
    layers_a = {"layer_1": ((0, 0, 16, 16), red)}
    layers_b = {"layer_1": ((0, 0, 16, 16), green)}

    # Warm scene A's reveal cache directly with one synthetic tile.
    scene_a_id = cap._scene_identity(manifest_a, layers_a)
    cap._active_scene_id = scene_a_id
    cap._reveal_cache[("layer_1", 0.5, 0.5, (0, 0))] = Image.new(
        "RGBA", (16, 16), (255, 0, 0, 255)
    )

    # Scene B shares the layer id but differs in pixels.
    scene_b_id = cap._scene_identity(manifest_b, layers_b)
    assert scene_b_id != scene_a_id
    cap.map_layers(layers_b, manifest_b, (16, 16), tmp_path, (0, 0))

    # The scene B call must have cleared scene A's cached tiles.
    assert ("layer_1", 0.5, 0.5, (0, 0)) not in cap._reveal_cache
