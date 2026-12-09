"""X-M1: the process-global texture store is bounded in bytes, not only by count.

``_texture_store`` is the sole owner of every plane that never reaches disk - the
PSD's base layers, the per-frame brush reveals, the per-frame interaction overlay.
With only ``TEXTURE_STORE_LIMIT`` in force, a 300-frame CPU render of
fixtures/sycan-front-shirt.psd at 1080x1920 parked 512 entries / 1293.8 MiB there
by frame 150 and never gave any of it back. These tests pin the byte budget that
replaced that ceiling-of-nothing, the LRU order that decides what leaves, and the
three public signatures the orchestrator, the design mockup, the interaction UI
and the debug surface call through.
"""

from collections import OrderedDict
from collections.abc import Iterator
from inspect import signature
from typing import Final

import pytest
from PIL import Image

from modules.compositor.src import utility_texture_registry as registry
from modules.compositor.src.taxonomy_compositor_cache_vo import (
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
    TEXTURE_STORE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.compositor.src.utility_texture_registry import (
    _entry_bytes,
    peek_texture,
    peek_texture_shared,
    store_texture,
    with_inline_pixels,
)

Store: Final = OrderedDict[str, Image.Image]
CERTIFIED_OUTPUT: Final = (1080, 1920)


def _plane_bytes(size: tuple[int, int]) -> int:
    """Return one RGBA plane's cost, measured the way the store measures it."""
    return raster_bytes(Image.new("RGBA", size))


CERTIFIED_PLANE_BYTES: Final = _plane_bytes(CERTIFIED_OUTPUT)
TINY_PLANE_BYTES: Final = _plane_bytes((8, 8))
# Two small planes fit, a third does not, so every eviction below is the byte
# budget firing and not the entry count.
TWO_TINY_PLANES: Final = 2 * TINY_PLANE_BYTES
FULL_PLANES_PAST_THE_BUDGET: Final = (
    TEXTURE_STORE_MAX_BYTES // CERTIFIED_PLANE_BYTES + 4
)


@pytest.fixture
def isolated_store() -> Iterator[Store]:
    """Give one test the whole store and put back exactly what it found.

    The registry is process-global, so a test that left planes behind would feed
    them to the next test's ``peek_texture``, and a store cleared without
    restoring would strand a test that expects a plane prepared elsewhere.
    """
    saved = list(registry._texture_store.items())
    registry._texture_store.clear()
    yield registry._texture_store
    registry._texture_store.clear()
    registry._texture_store.update(saved)


def _path(index: int) -> str:
    """Return the virtual path one synthetic plane is registered under."""
    return f"/tmp/scene-textures/layer-{index:06d}.png"


def _store_planes(count: int, size: tuple[int, int] = CERTIFIED_OUTPUT) -> int:
    """Store ``count`` solid planes and return the bytes they would have cost."""
    for index in range(count):
        store_texture(_path(index), Image.new("RGBA", size, (index % 255, 0, 0, 255)))
    return count * _plane_bytes(size)


def _retained_bytes(store: Store) -> int:
    """Sum the resident bytes of every measurable entry the store still holds."""
    return sum(_entry_bytes(image) for image in store.values())


def test_public_surface_keeps_its_signatures() -> None:
    """Consumers are mid-refactor: the three public calls may not move.

    ``store_texture`` keeps taking an ``object`` because callers hand it a
    plane's untyped ``image_data``. Bounding the store is the registry's problem,
    so no consumer had to be edited for the byte budget to apply.
    """
    assert list(signature(store_texture).parameters) == ["path_str", "image"]
    assert list(signature(peek_texture).parameters) == ["path_str"]
    assert list(signature(peek_texture_shared).parameters) == ["path_str"]
    assert list(signature(with_inline_pixels).parameters) == ["layers"]


def test_byte_ceiling_bounds_a_frame_stream(isolated_store: Store) -> None:
    """A stream of certified-size planes stays under the shipped budget.

    This is the 1293.8 MiB regression: the store used to keep every plane any
    frame rendered, so the entry count - not the frame stream - decided the peak.
    """
    written = _store_planes(FULL_PLANES_PAST_THE_BUDGET)

    assert written > TEXTURE_STORE_MAX_BYTES
    assert _retained_bytes(isolated_store) <= TEXTURE_STORE_MAX_BYTES
    assert len(isolated_store) < FULL_PLANES_PAST_THE_BUDGET


def test_only_the_newest_planes_stay_resident(isolated_store: Store) -> None:
    """The planes a frame just wrote are the planes it reads back."""
    _store_planes(FULL_PLANES_PAST_THE_BUDGET)

    assert peek_texture(_path(FULL_PLANES_PAST_THE_BUDGET - 1)) is not None
    assert peek_texture(_path(0)) is None


def test_unmeasurable_payload_stores_and_evicts_without_raising(
    isolated_store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A payload ``raster_bytes`` cannot price must not stall the budget.

    The store is a plain module-global dict, so anything already parked in it by
    an older code path takes part in every later eviction. Such an entry is
    priced at zero bytes - the measurable planes around it still hit the budget -
    and it still leaves the store through the entry-count limit.
    """
    monkeypatch.setattr(registry, "TEXTURE_STORE_MAX_BYTES", TWO_TINY_PLANES)
    monkeypatch.setattr(registry, "TEXTURE_STORE_LIMIT", 2)
    foreign: object = {"not": "a raster"}
    legacy_key = "/tmp/scene-textures/legacy.npy"
    isolated_store[legacy_key] = foreign

    for index in range(4):
        store_texture(_path(index), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    assert foreign not in isolated_store.values()
    assert legacy_key not in isolated_store
    assert len(isolated_store) <= 2
    assert _retained_bytes(isolated_store) <= TWO_TINY_PLANES


def test_a_zero_priced_entry_cannot_stall_the_byte_rule(
    isolated_store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Eviction continues after a pop that freed no bytes at all.

    An unmeasurable entry can sit at the front of the eviction queue. Stopping at
    the first pop would leave the store over its ceiling for the rest of the run,
    so the loop keeps evicting until the measurable bytes fit.
    """
    monkeypatch.setattr(registry, "TEXTURE_STORE_MAX_BYTES", TWO_TINY_PLANES)
    isolated_store["/tmp/scene-textures/legacy.npy"] = object()

    for index in range(4):
        store_texture(_path(index), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    assert _retained_bytes(isolated_store) == TWO_TINY_PLANES
    assert len(isolated_store) == 2


def test_non_raster_argument_is_still_refused_by_the_store(
    isolated_store: Store,
) -> None:
    """The gate that keeps uncopyable payloads out of ``peek_texture`` stays."""
    store_texture(_path(0), object())
    store_texture(_path(1), None)

    assert isolated_store == OrderedDict()


def test_oldest_unused_key_is_the_one_evicted(
    isolated_store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Recency, not insertion order, decides what the budget removes."""
    monkeypatch.setattr(registry, "TEXTURE_STORE_MAX_BYTES", TWO_TINY_PLANES)
    store_texture(_path(0), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))
    store_texture(_path(1), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    store_texture(_path(2), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    assert list(isolated_store) == [_path(1), _path(2)]


def test_a_hit_refreshes_recency_so_a_hot_plane_survives(
    isolated_store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A plane every frame reads back outranks a plane written once.

    Base-layer textures are stored during scene preparation and peeked on every
    frame after it, so LRU recency is what keeps them resident while the budget
    sheds the per-frame churn around them.
    """
    monkeypatch.setattr(registry, "TEXTURE_STORE_MAX_BYTES", TWO_TINY_PLANES)
    store_texture(_path(0), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))
    store_texture(_path(1), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))
    assert peek_texture(_path(0)) is not None

    store_texture(_path(2), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    assert list(isolated_store) == [_path(0), _path(2)]


def test_entry_count_limit_still_bounds_a_cheap_stream(isolated_store: Store) -> None:
    """The byte budget joins the count limit, it does not replace it.

    A document whose planes are all small never reaches the byte ceiling, so the
    entry count stays the only thing holding it; both ceilings must stay wired.
    """
    _store_planes(TEXTURE_STORE_LIMIT + 16, (1, 1))

    assert len(isolated_store) == TEXTURE_STORE_LIMIT


def test_entry_bytes_prices_a_raster_and_frees_anything_else() -> None:
    """``_entry_bytes`` defers to the shared arithmetic whenever it can use it."""
    assert _entry_bytes(Image.new("RGBA", (10, 20))) == 10 * 20 * 4
    assert _entry_bytes(Image.new("L", (10, 20))) == 10 * 20
    assert _entry_bytes(object()) == 0
    assert _entry_bytes({"size": (10, 20)}) == 0


def test_with_inline_pixels_still_resolves_a_registered_plane(
    isolated_store: Store,
) -> None:
    """The frame read path attaches registered pixels BY REFERENCE.

    ``peek_texture_shared`` replaces the old full-image copy: the renderer
    treats inline pixels as read-only shared state (it copies at its mutation
    boundary in ``resolve_layer_pixels``), so a per-frame copy of every plane
    bought nothing but memory bandwidth and transient allocation — and the
    neighbouring frames the motion-blur sampler retains each pinned their own
    copy of the same buffer. Eviction never mutates the attached image: the
    frame keeps the object it holds.
    """
    store_texture(_path(0), Image.new("RGBA", (6, 4), (9, 9, 9, 255)))
    layer = SceneLayer(
        layer_id="L1",
        name="Plane",
        kind=SceneLayerKind.DESIGN,
        texture_path=_path(0),
        transform=SceneTransform(),
    )
    unresolved = SceneLayer("L2", "Empty", SceneLayerKind.UI, "")

    resolved = with_inline_pixels([layer, unresolved])

    inline = resolved[0].image_data
    assert isinstance(inline, Image.Image)
    assert inline.size == (6, 4)
    assert inline is isolated_store[_path(0)]
    assert resolved[1] is unresolved


def test_peek_texture_shared_hands_out_the_stored_object(
    isolated_store: Store,
) -> None:
    """The read-only lookup shares; the copy lookup still copies.

    Two contracts side by side: frame-path consumers read through
    ``peek_texture_shared`` (same object the store holds), while callers that
    need an owned mutable buffer keep using ``peek_texture``, which must never
    hand out the registry's own image.
    """
    store_texture(_path(0), Image.new("RGBA", (6, 4), (1, 2, 3, 255)))

    shared = peek_texture_shared(_path(0))
    copied = peek_texture(_path(0))

    assert shared is isolated_store[_path(0)]
    assert copied is not isolated_store[_path(0)]
    assert shared is not None and copied is not None
    assert copied.size == shared.size
    assert peek_texture_shared(_path(99)) is None


def test_peek_texture_shared_refreshes_recency_like_the_copy(
    isolated_store: Store,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A shared read is still an LRU read: the hot plane outranks the cold one."""
    monkeypatch.setattr(registry, "TEXTURE_STORE_MAX_BYTES", TWO_TINY_PLANES)
    store_texture(_path(0), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))
    store_texture(_path(1), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))
    assert peek_texture_shared(_path(0)) is not None

    store_texture(_path(2), Image.new("RGBA", (8, 8), (0, 0, 0, 255)))

    assert list(isolated_store) == [_path(0), _path(2)]


def test_with_inline_pixels_falls_back_to_the_disk_png(
    tmp_path,
    isolated_store: Store,
) -> None:
    """An evicted layer with a durable PNG on disk is re-read instead of blank.

    ``with_inline_pixels`` first asks the LRU store; a store miss (eviction
    under TEXTURE_STORE_MAX_BYTES on a long render) must fall back to
    ``texture_path`` on disk, or the renderer degrades to a blank frame.
    """
    png_path = tmp_path / "layer_1.png"
    Image.new("RGBA", (6, 4), (9, 9, 9, 255)).save(png_path)
    layer = SceneLayer(
        layer_id="L1",
        name="Plane",
        kind=SceneLayerKind.DESIGN,
        texture_path=str(png_path),
        transform=SceneTransform(),
    )

    resolved = with_inline_pixels([layer])

    inline = resolved[0].image_data
    assert isinstance(inline, Image.Image)
    assert inline.size == (6, 4)
    assert inline.getpixel((0, 0)) == (9, 9, 9, 255)


def test_with_inline_pixels_missing_file_stays_blank(tmp_path, isolated_store: Store):
    """A store miss with no file on disk leaves the layer with no inline pixels."""
    missing = tmp_path / "never_written.png"
    layer = SceneLayer(
        layer_id="L1",
        name="Plane",
        kind=SceneLayerKind.DESIGN,
        texture_path=str(missing),
        transform=SceneTransform(),
    )

    resolved = with_inline_pixels([layer])

    assert resolved[0].image_data is None
