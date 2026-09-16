"""Tests for the shared LRU cache helpers, including the byte budget."""

from collections import OrderedDict

from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)

_NO_BYTE_LIMIT = 1 << 40


def _bytes_of(value: int) -> int:
    """Treat every cached int as exactly one byte, so budgets are countable."""
    del value
    return 1


def test_raster_bytes_counts_every_band() -> None:
    assert raster_bytes(Image.new("RGBA", (10, 20))) == 10 * 20 * 4
    assert raster_bytes(Image.new("L", (10, 20))) == 10 * 20


def test_byte_budget_evicts_before_the_count_limit_is_reached() -> None:
    cache: OrderedDict[str, int] = OrderedDict()

    for index in range(3):
        lru_store_bounded(
            cache,
            f"k{index}",
            2,
            limit=100,
            max_bytes=5,
            sizeof=lambda value: value,
        )

    assert list(cache) == ["k1", "k2"]
    assert sum(cache.values()) == 4


def test_count_limit_still_bounds_a_cheap_cache() -> None:
    cache: OrderedDict[str, int] = OrderedDict()

    for index in range(5):
        lru_store_bounded(
            cache,
            f"k{index}",
            1,
            limit=2,
            max_bytes=_NO_BYTE_LIMIT,
            sizeof=_bytes_of,
        )

    assert list(cache) == ["k3", "k4"]


def test_replacing_a_key_accounts_for_its_bytes_once() -> None:
    cache: OrderedDict[str, int] = OrderedDict({"a": 4})

    # Budget 6 fits one 4-byte entry: counting the re-inserted value twice would
    # evict the only entry and leave the cache empty.
    lru_store_bounded(
        cache,
        "a",
        4,
        limit=100,
        max_bytes=6,
        sizeof=lambda value: value,
    )

    assert list(cache) == ["a"]
    assert sum(cache.values()) == 4


def test_recency_survives_a_hit_so_the_hot_entry_is_not_evicted() -> None:
    cache: OrderedDict[str, int] = OrderedDict([("a", 1), ("b", 1)])
    assert lru_lookup(cache, "a") == 1

    lru_store_bounded(
        cache,
        "c",
        1,
        limit=2,
        max_bytes=_NO_BYTE_LIMIT,
        sizeof=_bytes_of,
    )

    assert list(cache) == ["a", "c"]


def test_a_value_larger_than_the_budget_is_not_retained() -> None:
    cache: OrderedDict[str, int] = OrderedDict()

    lru_store_bounded(
        cache,
        "huge",
        10,
        limit=100,
        max_bytes=4,
        sizeof=lambda value: value,
    )

    assert cache == OrderedDict()
