"""
Module: Adapter_Cupy_Backend.py

Tujuan:
    Implementasi CompositingBackend menggunakan CUDA (CuPy) untuk akselerasi GPU.

Masalah:
    Komposisi layer gambar resolusi tinggi pada CPU terlalu lambat untuk timeline produksi yang ketat.

Solusi:
    GpuBackendAdapter memindahkan data gambar ke memory GPU dan melakukan operasi manipulasi (resize, blend) secara paralel menggunakan CuPy.
"""

from typing import Any
import numpy as np
import importlib.util

try:
    import cupy as cp
    import cupyx.scipy.ndimage

    HAS_GPU_BACKEND = True
except ImportError:
    HAS_GPU_BACKEND = False

try:
    from PIL import Image
except ImportError:
    Image = None

from src.infrastructure._03_external.external_protocol import (
    CompositingBackend,
    CompositorPort,
)


class GpuBackendAdapter(CompositingBackend):
    """
    CuPy-based backend adapter.
    Performs all operations on GPU.
    """

    RGBA_CHANNELS = 4

    def __init__(self, compositor: CompositorPort):
        if not HAS_GPU_BACKEND:
            raise ImportError("CuPy not installed or GPU not available")
        self.compositor = compositor

    def copy(self, image: Any) -> Any:
        return cp.copy(image)

    def resize(self, image: Any, size: tuple[int, int]) -> Any:
        target_w, target_h = size
        h, w, _ = image.shape
        zoom_h = target_h / h
        zoom_w = target_w / w
        return cupyx.scipy.ndimage.zoom(
            image, (zoom_h, zoom_w, 1), order=1, mode="constant", cval=0.0
        )

    def paste(self, target: Any, source: Any, pos: tuple[int, int]) -> None:
        x, y = pos
        self.compositor.calculate_blend(target, source, int(x), int(y))

    def get_size(self, image: Any) -> tuple[int, int]:
        h, w, _ = image.shape
        return w, h

    def is_rgba(self, image: Any) -> bool:
        return bool(image.shape[2] == self.RGBA_CHANNELS)

    def create_blank(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Any:
        # normalized color (0.0 to 1.0)
        norm_color = cp.array([c / 255.0 for c in color], dtype=cp.float32)
        # Create H, W, 4 array filled with color
        return cp.full((height, width, 4), norm_color, dtype=cp.float32)

    def alpha_composite(self, base: Any, overlay: Any) -> Any:
        # Simple GPU alpha composite: out = overlay + base * (1 - overlay_alpha)
        # Assuming RGBA float32 arrays 0.0-1.0
        # This is a bit simplified, but GpuBackend mostly uses paste/blend.
        # For a full frame blend:
        alpha = overlay[:, :, 3:4]
        return overlay + base * (1.0 - alpha)

    def to_device(self, image: Any) -> Any:
        if hasattr(image, "convert"):
            arr = np.array(image.convert("RGBA")).astype(np.float32) / 255.0
        elif isinstance(image, np.ndarray):
            arr = image.astype(np.float32)
            if arr.dtype == np.uint8:
                arr /= 255.0
        elif isinstance(image, cp.ndarray):
            return image
        else:
            arr = image
        return cp.asarray(arr)

    def to_cpu(self, image: Any) -> Any:
        if Image is None:
            raise RuntimeError("PIL not available")
        arr = cp.asnumpy(image)
        arr_u8 = (arr * 255).astype(np.uint8)
        return Image.fromarray(arr_u8, mode="RGBA")
