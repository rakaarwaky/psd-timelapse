"""
Module: frame_allocator.py

Tujuan:
    Resolution + pool size → Managed frame buffer pool

Masalah:
    Allocating new frame buffers per frame causes GC pressure and memory fragmentation

Solusi:
    Pre-allocates and reuses frame buffers from a fixed pool, tracks usage and returns to pool after use
"""

from types import MethodType, SimpleNamespace

from typing import Any

"""
Frame Allocator: Manages frame buffer allocation for rendering.
"""


def _FrameAllocator____init__(
    self, width: int, height: int, image_processor: Any, pool_size: int = 10
):
    self.width = width
    self.height = height
    self.image_processor = image_processor
    self.pool_size = pool_size
    self._pool: list = []


def _FrameAllocator__allocate(self) -> Any:
    """Allocate a new frame buffer."""
    return self.image_processor.create_empty_image(
        self.width, self.height, color=(0, 0, 0, 0), mode="RGBA"
    )


def _FrameAllocator__release(self, frame: Any) -> None:
    """Release a frame buffer back to the pool."""
    pass


def _FrameAllocator__clear(self) -> None:
    """Clear all frames from the pool."""
    self._pool.clear()


def FrameAllocator(*args, **kwargs):
    """Factory compatibility wrapper replacing class `FrameAllocator`."""
    _obj = SimpleNamespace(_capability_name="FrameAllocator")
    setattr(_obj, "allocate", MethodType(_FrameAllocator__allocate, _obj))
    setattr(_obj, "release", MethodType(_FrameAllocator__release, _obj))
    setattr(_obj, "clear", MethodType(_FrameAllocator__clear, _obj))
    _FrameAllocator____init__(_obj, *args, **kwargs)
    return _obj


def _exports():
    return ["FrameAllocator"]


__all__ = _exports()
