"""Unit tests for the unified surface cache (E2 hit reuse, P1-4 guards).

``CapabilitiesSurfaceManager`` is the single pixel-resolution boundary for both
rasterizer backends, so a cache hit must hand back the shared instance instead
of a copy, and a texture that cannot be used (undecodable or oversized) must
degrade to the blank placeholder loudly and stay out of the cache.
"""

import logging
from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.renderer.src import capabilities_surface_manager
from modules.renderer.src.capabilities_surface_manager import (
    CapabilitiesSurfaceManager,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    blank_texture,
    surface_cache_key,
)

_LOGGER_NAME = "modules.renderer.src.capabilities_surface_manager"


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


def _solid_texture(path: Path, size: tuple[int, int], color: tuple[int, ...]) -> Path:
    Image.new("RGBA", size, color).save(path)
    return path


def test_cache_hit_returns_same_object_without_copy(tmp_path: Path) -> None:
    """E2: a hit hands back the cached instance, not a per-call copy."""
    texture = _solid_texture(tmp_path / "tex.png", (6, 4), (10, 20, 30, 255))
    manager = CapabilitiesSurfaceManager()

    first = manager.resolve_layer_image(_layer(str(texture)))
    second = manager.resolve_layer_image(_layer(str(texture)))

    assert first is second


def test_undecodable_texture_returns_blank_and_is_not_cached(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """P1-4: a decode failure degrades to the blank placeholder and logs."""
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"this is not a png")
    manager = CapabilitiesSurfaceManager()

    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        resolved = manager.resolve_layer_image(_layer(str(broken)))

    assert resolved.tobytes() == blank_texture().tobytes()
    assert any(
        "texture decode failed" in record.getMessage() for record in caplog.records
    )
    assert manager.surface_handle(_layer(str(broken))).cached is False


def test_oversized_texture_is_rejected_and_not_cached(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """P1-4: a texture above the pixel budget never reaches the cache."""
    monkeypatch.setattr(capabilities_surface_manager, "MAX_TEXTURE_PIXELS", 8)
    texture = _solid_texture(tmp_path / "big.png", (6, 4), (10, 20, 30, 255))
    manager = CapabilitiesSurfaceManager()

    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        resolved = manager.resolve_layer_image(_layer(str(texture)))

    assert resolved.tobytes() == blank_texture().tobytes()
    assert any(
        "texture rejected oversized" in record.getMessage() for record in caplog.records
    )
    assert manager.surface_handle(_layer(str(texture))).cached is False


def test_oversized_texture_is_rejected_before_pixels_are_decoded(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """P1-4: the budget fires on the file header, not after a full decode."""
    calls: list[int] = []
    monkeypatch.setattr(capabilities_surface_manager, "MAX_TEXTURE_PIXELS", 8)

    def _recording_resolve(layer: SceneLayer) -> Image.Image:
        calls.append(1)
        return Image.new("RGBA", (6, 4), (0, 0, 0, 0))

    monkeypatch.setattr(
        capabilities_surface_manager, "resolve_layer_pixels", _recording_resolve
    )
    texture = _solid_texture(tmp_path / "big.png", (6, 4), (10, 20, 30, 255))
    manager = CapabilitiesSurfaceManager()

    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        resolved = manager.resolve_layer_image(_layer(str(texture)))

    assert resolved.tobytes() == blank_texture().tobytes()
    assert calls == []
    assert any(
        "texture rejected oversized" in record.getMessage() for record in caplog.records
    )


def test_within_pixel_budget_is_cached(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The pixel budget only rejects: an equal-or-smaller texture still caches."""
    monkeypatch.setattr(capabilities_surface_manager, "MAX_TEXTURE_PIXELS", 24)
    texture = _solid_texture(tmp_path / "ok.png", (6, 4), (10, 20, 30, 255))
    manager = CapabilitiesSurfaceManager()

    with caplog.at_level(logging.WARNING, logger=_LOGGER_NAME):
        resolved = manager.resolve_layer_image(_layer(str(texture)))

    assert resolved.size == (6, 4)
    assert manager.surface_handle(_layer(str(texture))).cached is True
    assert not [r for r in caplog.records if r.levelno == logging.WARNING]


def test_shared_texture_different_opacity_yields_different_pixels(
    tmp_path: Path,
) -> None:
    """D1: opacity is baked into the pixels, so it must be in the key."""
    texture = _solid_texture(tmp_path / "tex.png", (4, 4), (10, 20, 30, 200))
    manager = CapabilitiesSurfaceManager()

    opaque = manager.resolve_layer_image(_layer(str(texture), opacity=1.0))
    faded = manager.resolve_layer_image(_layer(str(texture), opacity=0.5))

    assert next(iter(opaque.getchannel("A").get_flattened_data())) == 200
    assert next(iter(faded.getchannel("A").get_flattened_data())) == 100
    assert opaque.tobytes() != faded.tobytes()


def test_surface_handle_reports_canonical_key_and_cached(
    tmp_path: Path,
) -> None:
    """surface_handle resolves through the cache and reports its identity."""
    texture = _solid_texture(tmp_path / "tex.png", (6, 4), (10, 20, 30, 255))
    layer = _layer(str(texture))
    manager = CapabilitiesSurfaceManager()

    handle = manager.surface_handle(layer)

    assert handle.key == surface_cache_key(layer)
    assert (handle.width, handle.height) == (6, 4)
    assert handle.cached is True


def test_byte_ceiling_evicts_the_oldest_plane_from_the_instance_cache(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """X-M1: the per-instance cache is bounded in bytes, not only by entry count.

    ``cache_limit`` is set far above the number of textures fed in, so the only
    rule that can evict anything here is the byte budget.
    """
    budget = 2 * raster_bytes(Image.new("RGBA", (8, 8)))
    monkeypatch.setattr(capabilities_surface_manager, "TEXTURE_STORE_MAX_BYTES", budget)
    paths = [
        _solid_texture(tmp_path / f"tex{i}.png", (8, 8), (i, 0, 0, 255))
        for i in range(3)
    ]
    manager = CapabilitiesSurfaceManager(cache_limit=99)

    first = manager.resolve_layer_image(_layer(str(paths[0])))
    second = manager.resolve_layer_image(_layer(str(paths[1])))
    third = manager.resolve_layer_image(_layer(str(paths[2])))

    assert manager.resolve_layer_image(_layer(str(paths[2]))) is third
    assert manager.resolve_layer_image(_layer(str(paths[1]))) is second
    assert manager.resolve_layer_image(_layer(str(paths[0]))) is not first


def test_instance_cache_reuses_the_shared_texture_store_ceiling() -> None:
    """The capability imports one budget for all RGBA planes; it declares none."""
    source = Path(capabilities_surface_manager.__file__).read_text(encoding="utf-8")
    assert "TEXTURE_STORE_MAX_BYTES" in source
    assert "_MAX_BYTES" not in source.replace("TEXTURE_STORE_MAX_BYTES", "")
