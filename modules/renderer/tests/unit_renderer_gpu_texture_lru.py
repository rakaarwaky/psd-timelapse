"""Unit tests for the bounded, lock-guarded GPU texture-handle cache.

``_TEXTURE_CACHE`` is the process-global map of GL texture handles shared by
every render. These tests fake the GL layer so the cache contract can be
pinned without EGL: a second bind of the same canonical key must reuse the
handle instead of re-uploading, the map must never grow past
``GPU_TEXTURE_CACHE_LIMIT`` (with evicted handles deleted), every mutation must
be serialised by ``_PIPELINE_LOCK``, and release must clear it completely.
"""

import itertools
import threading

import pytest
from PIL import Image

from modules.shared.src.renderer import utility_gpu_rasterizer
from modules.shared.src.renderer.utility_gpu_rasterizer import (
    _TEXTURE_CACHE,
    _bind_layer_texture,
    _release_texture_cache,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    BLANK_TEXTURE,
    surface_cache_key,
)

_GL_NAMES = (
    "glGenTextures",
    "glBindTexture",
    "glTexParameteri",
    "glTexImage2D",
    "glDeleteTextures",
)


@pytest.fixture(autouse=True)
def _isolate_process_global_state() -> object:
    """The texture cache and the manager bind are process-global."""
    utility_gpu_rasterizer.bind_surface_manager(None)
    _TEXTURE_CACHE.clear()
    yield
    _TEXTURE_CACHE.clear()
    utility_gpu_rasterizer.bind_surface_manager(None)


def _layer(index: int) -> SceneLayer:
    return SceneLayer(
        layer_id=f"L{index}",
        name=f"Layer {index}",
        kind=SceneLayerKind.DESIGN,
        texture_path=f"p/{index}.png",
        transform=SceneTransform(),
    )


def _sourceless_layer() -> SceneLayer:
    return SceneLayer(
        layer_id="L-void",
        name="Void",
        kind=SceneLayerKind.DESIGN,
        texture_path="",
        transform=SceneTransform(),
    )


class _TextureGlProbe:
    """Fake the texture GL calls, recording handles handed out and deleted."""

    def __init__(self) -> None:
        self._ids = itertools.count(1)
        self._lock = threading.Lock()
        self.created: list[int] = []
        self.deleted: list[int] = []
        self.bound: list[int] = []
        self.uploads = 0

    def glGenTextures(self, _count: int) -> int:
        tex_id = next(self._ids)
        with self._lock:
            self.created.append(tex_id)
        return tex_id

    def glBindTexture(self, _target: int, tex_id: int) -> None:
        with self._lock:
            self.bound.append(int(tex_id))

    def glTexParameteri(self, *_args: object) -> None:
        return None

    def glTexImage2D(self, *_args: object) -> None:
        with self._lock:
            self.uploads += 1

    def glDeleteTextures(self, ids: list[int]) -> None:
        with self._lock:
            self.deleted.extend(ids)


def _install_gl_probe(
    monkeypatch: pytest.MonkeyPatch,
) -> _TextureGlProbe:
    """Route every texture call of the module through one recording probe."""
    probe = _TextureGlProbe()
    for name in _GL_NAMES:
        monkeypatch.setattr(utility_gpu_rasterizer, name, getattr(probe, name))
    monkeypatch.setattr(
        utility_gpu_rasterizer,
        "_resolve_pixels",
        lambda _layer: Image.new("RGBA", (8, 6), (1, 2, 3, 255)),
    )
    return probe


def test_second_bind_of_same_key_reuses_handle_without_reupload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cache hit binds the stored handle and uploads nothing."""
    probe = _install_gl_probe(monkeypatch)
    layer = _layer(1)

    first_tex, first_size = _bind_layer_texture(layer, [])
    second_tex, second_size = _bind_layer_texture(layer, [])

    assert first_size == (8, 6) == second_size
    assert first_tex == second_tex
    assert probe.created == [first_tex]
    assert probe.uploads == 1
    assert _TEXTURE_CACHE[surface_cache_key(layer)] == (first_tex, 8, 6)


def test_opacity_change_is_a_separate_handle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """D1: the canonical key keeps differing layers from sharing a handle."""
    probe = _install_gl_probe(monkeypatch)
    base = _layer(1)
    faded = SceneLayer(
        layer_id=base.layer_id,
        name=base.name,
        kind=base.kind,
        texture_path=base.texture_path,
        transform=base.transform,
        opacity=0.5,
    )

    first_tex, _ = _bind_layer_texture(base, [])
    second_tex, _ = _bind_layer_texture(faded, [])

    assert first_tex != second_tex
    assert len(probe.created) == 2
    assert len(_TEXTURE_CACHE) == 2


def test_cache_is_bounded_and_evicts_oldest_handles(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Inserting past the limit drops the least-recently-used handles."""
    probe = _install_gl_probe(monkeypatch)
    limit = 4
    monkeypatch.setattr(utility_gpu_rasterizer, "GPU_TEXTURE_CACHE_LIMIT", limit)

    for index in range(limit + 5):
        _bind_layer_texture(_layer(index), [])

    assert len(_TEXTURE_CACHE) == limit
    assert probe.deleted == probe.created[:5]
    survivors = [entry[0] for entry in _TEXTURE_CACHE.values()]
    assert set(survivors).isdisjoint(probe.deleted)
    assert list(_TEXTURE_CACHE) == [
        surface_cache_key(_layer(index)) for index in range(5, limit + 5)
    ]


def test_uncacheable_layer_handle_is_returned_as_transient(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A layer without a cacheable source is uploaded once and released."""
    probe = _install_gl_probe(monkeypatch)
    transient: list[int] = []

    tex_id, size = _bind_layer_texture(_sourceless_layer(), transient)

    assert size == (8, 6)
    assert transient == [tex_id]
    assert _TEXTURE_CACHE == {}
    assert probe.deleted == []


def test_blank_placeholder_stays_out_of_the_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A degraded layer's blank upload must stay transient, not poison its key."""
    probe = _install_gl_probe(monkeypatch)
    monkeypatch.setattr(
        utility_gpu_rasterizer, "_resolve_pixels", lambda _layer: BLANK_TEXTURE
    )
    transient: list[int] = []

    tex_id, size = _bind_layer_texture(_layer(1), transient)

    assert size == (1, 1)
    assert transient == [tex_id]
    assert _TEXTURE_CACHE == {}
    assert probe.deleted == []


def test_concurrent_binds_keep_cache_consistent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_PIPELINE_LOCK`` must serialize lookups, inserts and eviction pops."""
    probe = _install_gl_probe(monkeypatch)
    limit = 8
    monkeypatch.setattr(utility_gpu_rasterizer, "GPU_TEXTURE_CACHE_LIMIT", limit)

    thread_count = 6
    keys_per_thread = 6
    barrier = threading.Barrier(thread_count)
    failures: list[BaseException] = []
    failures_lock = threading.Lock()

    def _worker(thread_index: int) -> None:
        try:
            barrier.wait(timeout=30)
            for offset in range(keys_per_thread):
                _bind_layer_texture(_layer(thread_index * 100 + offset), [])
        except (RuntimeError, OSError, TypeError, ValueError) as exc:
            with failures_lock:
                failures.append(exc)

    threads = [
        threading.Thread(target=_worker, args=(index,), daemon=True)
        for index in range(thread_count)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=60)

    assert failures == []
    assert all(not thread.is_alive() for thread in threads)
    total = thread_count * keys_per_thread
    assert len(probe.created) == total
    assert len(_TEXTURE_CACHE) == limit
    assert len(probe.deleted) == total - limit
    assert set(probe.deleted).isdisjoint(entry[0] for entry in _TEXTURE_CACHE.values())


def test_release_deletes_every_cached_handle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Release drains the cache: nothing may survive into the next pipeline."""
    probe = _install_gl_probe(monkeypatch)
    for index in range(3):
        _bind_layer_texture(_layer(index), [])

    _release_texture_cache()

    assert _TEXTURE_CACHE == {}
    assert probe.deleted == probe.created
