"""
Module: Adapter_MemoryCache.py

Tujuan:
    Implementasi CachePort berbasis memori (in-memory).

Masalah:
    Penyimpanan data sementara yang cepat tanpa overhead sistem database atau cache eksternal (seperti Redis).

Solusi:
    AdapterMemoryCache menggunakan dictionary Python sederhana untuk menyimpan pasangan key-value dengan statistik dasar hit/miss.
"""

from typing import Any

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    CachePort,
)


class AdapterMemoryCache(CachePort, AdapterMixin):
    """
    Simple in-memory cache using Python dict.
    No TTL support in this basic version, unbounded size.
    """

    def __init__(self) -> None:
        self._cache: dict[str, Any] = {}
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Any | None:
        if key in self._cache:
            self._hits += 1
            return self._cache[key]
        self._misses += 1
        return None

    def set(self, key: str, value: Any, ttl_seconds: int | None = None) -> None:
        # TTL not implemented in simple version
        self._cache[key] = value

    def has(self, key: str) -> bool:
        return key in self._cache

    def invalidate(self, key: str) -> None:
        self._cache.pop(key, None)

    def clear(self) -> None:
        self._cache.clear()
        self._hits = 0
        self._misses = 0

    def stats(self) -> dict[str, Any]:
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0.0
        return {
            "entries": len(self._cache),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate_percent": round(hit_rate, 2),
        }

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="In-Memory Cache",
            version="1.0.0",
            library_name="dict",
            library_version="Standard Library",
            capabilities=("caching", "stats", "in_memory"),
        )

    def health_check(self) -> bool:
        """Memory is (usually) available."""
        return True
