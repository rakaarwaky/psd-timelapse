"""X-M1: the renderer's module-global path pixel cache is byte-bounded as well.

``_PATH_PIXEL_CACHE`` holds one decoded RGBA plane per texture path behind a
512-entry count limit - the same shape the compositor's texture store had before
its own byte budget landed, and the same unsolvable arithmetic: entries say
nothing about memory when every entry is a frame. Hot-path traffic normally never
reaches it, because ``CapabilitiesSurfaceManager`` owns an instance cache that
shadows it, so these tests call ``resolve_layer_pixels`` directly. That is the
path a caller going straight to the taxonomy takes, and it is the one the census
found empty only because nobody on the certified route uses it.
"""

from collections import OrderedDict
from collections.abc import Iterator
from pathlib import Path
from typing import Final

import pytest
from PIL import Image

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    TEXTURE_STORE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.renderer.src import taxonomy_renderer_vo as renderer_vo
from modules.renderer.src.taxonomy_renderer_vo import (
    _PATH_PIXEL_CACHE,
    resolve_layer_pixels,
)

Store: Final = OrderedDict[str, Image.Image]
CERTIFIED_OUTPUT: Final = (1080, 1920)
TINY_TEXTURE_BYTES: Final = raster_bytes(Image.new("RGBA", (8, 8)))
FULL_TEXTURES_PAST_THE_BUDGET: Final = (
    TEXTURE_STORE_MAX_BYTES // (CERTIFIED_OUTPUT[0] * CERTIFIED_OUTPUT[1] * 4) + 4
)


@pytest.fixture
def isolated_cache() -> Iterator[Store]:
    """Hand one test the whole cache and put back exactly what it found."""
    saved = list(_PATH_PIXEL_CACHE.items())
    _PATH_PIXEL_CACHE.clear()
    yield _PATH_PIXEL_CACHE
    _PATH_PIXEL_CACHE.clear()
    _PATH_PIXEL_CACHE.update(saved)


def _texture(tmp_path: Path, index: int, size: tuple[int, int]) -> str:
    """Write one solid RGBA texture and return its path."""
    path = tmp_path / f"layer-{index:06d}.png"
    Image.new("RGBA", size, (index % 255, 0, 0, 255)).save(path)
    return str(path)


def _layer(texture_path: str) -> SceneLayer:
    """Build a path-only layer, so resolution has to go through the cache."""
    return SceneLayer(
        layer_id="L1",
        name="Layer",
        kind=SceneLayerKind.DESIGN,
        texture_path=texture_path,
        transform=SceneTransform(),
    )


def _retained_bytes(store: Store) -> int:
    """Sum the resident bytes of every cached plane."""
    return sum(raster_bytes(image) for image in store.values())


def test_byte_ceiling_bounds_a_stream_of_decoded_textures(
    tmp_path: Path,
    isolated_cache: Store,
) -> None:
    """Decoding more planes than the budget holds leaves the budget behind."""
    for index in range(FULL_TEXTURES_PAST_THE_BUDGET):
        resolve_layer_pixels(_layer(_texture(tmp_path, index, CERTIFIED_OUTPUT)))

    assert _retained_bytes(isolated_cache) <= TEXTURE_STORE_MAX_BYTES
    assert len(isolated_cache) < FULL_TEXTURES_PAST_THE_BUDGET


def test_cache_holds_the_newest_textures_a_stream_reached(
    tmp_path: Path,
    isolated_cache: Store,
) -> None:
    """The plane just decoded stays; the one from the first frame does not."""
    first = _texture(tmp_path, 0, CERTIFIED_OUTPUT)
    last = _texture(tmp_path, FULL_TEXTURES_PAST_THE_BUDGET - 1, CERTIFIED_OUTPUT)
    for index in range(FULL_TEXTURES_PAST_THE_BUDGET):
        resolve_layer_pixels(_layer(_texture(tmp_path, index, CERTIFIED_OUTPUT)))

    assert last in isolated_cache
    assert first not in isolated_cache


def test_oldest_unused_key_is_the_one_evicted(
    tmp_path: Path,
    isolated_cache: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Recency, not insertion order, decides what the budget removes."""
    monkeypatch.setattr(renderer_vo, "TEXTURE_STORE_MAX_BYTES", 2 * TINY_TEXTURE_BYTES)
    first = _texture(tmp_path, 0, (8, 8))
    second = _texture(tmp_path, 1, (8, 8))
    resolve_layer_pixels(_layer(first))
    resolve_layer_pixels(_layer(second))

    resolve_layer_pixels(_layer(_texture(tmp_path, 2, (8, 8))))

    assert list(isolated_cache) == [second, _texture(tmp_path, 2, (8, 8))]
    assert first not in isolated_cache


def test_a_hit_refreshes_recency_so_a_hot_texture_survives(
    tmp_path: Path,
    isolated_cache: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A texture every frame reads outranks one read once.

    Static layers resolve through this cache on every frame they are visible, so
    the recency a lookup leaves behind is what keeps them resident while the
    budget sheds the textures a single frame used.
    """
    monkeypatch.setattr(renderer_vo, "TEXTURE_STORE_MAX_BYTES", 2 * TINY_TEXTURE_BYTES)
    hot = _texture(tmp_path, 0, (8, 8))
    resolve_layer_pixels(_layer(hot))
    resolve_layer_pixels(_layer(_texture(tmp_path, 1, (8, 8))))
    resolve_layer_pixels(_layer(hot))

    resolve_layer_pixels(_layer(_texture(tmp_path, 2, (8, 8))))

    assert hot in isolated_cache
    assert _texture(tmp_path, 1, (8, 8)) not in isolated_cache


def test_entry_count_limit_still_bounds_a_cheap_stream(
    tmp_path: Path,
    isolated_cache: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The byte ceiling joins the entry count, it does not replace it."""
    monkeypatch.setattr(renderer_vo, "RENDER_TEXTURE_CACHE_LIMIT", 2)
    for index in range(4):
        resolve_layer_pixels(_layer(_texture(tmp_path, index, (1, 1))))

    assert len(isolated_cache) == 2


def test_the_budget_is_the_shared_texture_store_ceiling() -> None:
    """One raster class, one number: this module declares no byte budget of its own.

    A plane cached here and a plane parked in the compositor's texture store cost
    the same, so a second constant would only be a second number to keep in sync.
    """
    owned = [name for name in vars(renderer_vo) if name.endswith("_MAX_BYTES")]

    assert owned == ["TEXTURE_STORE_MAX_BYTES"]
    assert renderer_vo.TEXTURE_STORE_MAX_BYTES == TEXTURE_STORE_MAX_BYTES
