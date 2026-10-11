"""Regression pins for Pillow decompression bombs on the decode paths.

``Image.DecompressionBombError`` inherits from bare ``Exception``, not from
``OSError`` or ``ValueError``, so it escaped the decode guards and aborted a
render instead of degrading. A PNG whose declared size exceeds
``2 * Image.MAX_IMAGE_PIXELS`` must reach the blank placeholder through both
the surface manager and the unbound GPU fallback, and stay out of the cache.
"""

import logging
import struct
import zlib
from pathlib import Path

import pytest

from modules.shared.src.renderer import utility_gpu_rasterizer
from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.shared.src.renderer.utility_gpu_rasterizer import _TEXTURE_CACHE
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import blank_texture

_LOGGER_NAME = "modules.renderer.src.capabilities_surface_manager"


@pytest.fixture(autouse=True)
def _isolate_process_global_state() -> object:
    """The GPU fallback consults the process-global manager bind and cache."""
    utility_gpu_rasterizer.bind_surface_manager(None)
    _TEXTURE_CACHE.clear()
    yield
    _TEXTURE_CACHE.clear()
    utility_gpu_rasterizer.bind_surface_manager(None)


def _layer(
    texture_path: str,
    opacity: float = 1.0,
    layer_id: str = "L1",
) -> SceneLayer:
    return SceneLayer(
        layer_id=layer_id,
        name="Layer",
        kind=SceneLayerKind.DESIGN,
        texture_path=texture_path,
        transform=SceneTransform(),
        opacity=opacity,
    )


def _write_fake_png(path: Path, w: int, h: int) -> None:
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    ihdr = (
        struct.pack(">I", 13)
        + b"IHDR"
        + ihdr_data
        + struct.pack(">I", zlib.crc32(b"IHDR" + ihdr_data) & 0xFFFFFFFF)
    )
    idat_raw = zlib.compress(b"\x00" * 64)
    idat = (
        struct.pack(">I", len(idat_raw))
        + b"IDAT"
        + idat_raw
        + struct.pack(">I", zlib.crc32(b"IDAT" + idat_raw) & 0xFFFFFFFF)
    )
    iend = (
        struct.pack(">I", 0)
        + b"IEND"
        + struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF)
    )
    path.write_bytes(sig + ihdr + idat + iend)


def test_decompression_bomb_degrades_to_blank_and_is_not_cached(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """200M declared px (>2x MAX_IMAGE_PIXELS) must degrade, never raise."""
    bomb = tmp_path / "bomb.png"
    _write_fake_png(bomb, 20000, 10000)
    manager = CapabilitiesSurfaceManager()

    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        resolved = manager.resolve_layer_image(_layer(str(bomb)))

    assert resolved.tobytes() == blank_texture().tobytes()
    assert manager.surface_handle(_layer(str(bomb))).cached is False
    assert any(
        "texture decode failed" in record.getMessage()
        or "texture rejected oversized" in record.getMessage()
        for record in caplog.records
    )


def test_gpu_fallback_resolve_pixels_degrades_on_bomb(tmp_path: Path) -> None:
    """The unbound GPU fallback returns the blank placeholder for a bomb."""
    bomb = tmp_path / "bomb.png"
    _write_fake_png(bomb, 20000, 10000)

    img = utility_gpu_rasterizer._resolve_pixels(_layer(str(bomb)))

    assert img.size == (1, 1)
    assert img.getpixel((0, 0)) == (0, 0, 0, 0)
