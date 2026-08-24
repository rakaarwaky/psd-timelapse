"""Bounded LRU-cache primitives for module-level texture and shell caches."""

from collections import OrderedDict
from collections.abc import Hashable


def lru_lookup[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT], key: KeyT
) -> ValueT | None:
    """Return the cached value and refresh its recency, or None when absent."""
    value = cache.get(key)
    if value is not None:
        cache.move_to_end(key)
    return value


def lru_store[KeyT: Hashable, ValueT](
    cache: OrderedDict[KeyT, ValueT],
    key: KeyT,
    value: ValueT,
    limit: int,
) -> None:
    """Insert or refresh an entry, evicting least-recently-used items beyond limit."""
    cache[key] = value
    cache.move_to_end(key)
    while len(cache) > limit:
        cache.popitem(last=False)


__all__ = ["lru_lookup", "lru_store"]
