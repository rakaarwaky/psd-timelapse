"""Unit tests for the per-layer blend-mode state in the GPU rasterizer.

Covers the two branches of ``_set_layer_blend_state``:

* the pure-GL branch — ``normal`` / ``multiply`` / ``screen`` resolve to a
  single ``glBlendFunc`` call with the correct factor pair;
* the targeted CPU fallback — ``overlay`` / ``color_burn`` read the current
  default framebuffer back, run the shared ``blend_nonnormal`` CPU composite,
  and re-upload the result as a fresh texture bound for the layer draw.

The GL bindings and the ARB extension probe are mocked so the tests run on a
host without a GPU.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
)
from modules.renderer.src import taxonomy_renderer_blend_vo as g


def _layer(mode: str) -> SceneLayer:
    return SceneLayer(
        layer_id=f"layer-{mode}",
        name=f"layer-{mode}",
        kind=SceneLayerKind.DESIGN,
        texture_path=f"{mode}.png",
        blend_mode=mode,
    )


@pytest.fixture(autouse=True)
def _clear_ext_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    g._ext_cache.clear()


def _mock_gl(
    monkeypatch: pytest.MonkeyPatch,
    *,
    ext_available: bool,
) -> tuple[MagicMock, MagicMock, MagicMock]:
    """Patch the GL surface; return (glBlendFunc, glReadPixels, glTexImage2D)."""
    blend_func = MagicMock(name="glBlendFunc")
    read_pixels = MagicMock(name="glReadPixels")
    tex_image = MagicMock(name="glTexImage2D")
    gen_tex = MagicMock(name="glGenTextures", return_value=0x7F00)
    monkeypatch.setattr(g, "glBlendFunc", blend_func)
    monkeypatch.setattr(g, "glReadPixels", read_pixels)
    monkeypatch.setattr(g, "glTexImage2D", tex_image)
    monkeypatch.setattr(g, "glGenTextures", gen_tex)
    monkeypatch.setattr(g, "glBindFramebuffer", MagicMock(name="glBindFramebuffer"))
    monkeypatch.setattr(g, "glBindTexture", MagicMock(name="glBindTexture"))
    monkeypatch.setattr(g, "glTexParameteri", MagicMock(name="glTexParameteri"))
    monkeypatch.setattr(g, "glDeleteTextures", MagicMock(name="glDeleteTextures"))
    monkeypatch.setattr(
        g,
        "_gl_context_has_arb_blend_func_extended",
        lambda: ext_available,
    )
    return blend_func, read_pixels, tex_image


def _make_fake_readback(width: int, height: int) -> bytes:
    """Return one opaque white RGBA frame as glReadPixels would."""
    return bytes([255] * (width * height * 4))


def _patch_pixels(
    monkeypatch: pytest.MonkeyPatch,
    width: int,
    height: int,
) -> Any:
    """Force the rasterizer's ``_resolve_pixels`` to a known half-transparent layer.

    Returns the patched ``_resolve_pixels`` callable so callers can pass it
    as ``resolve_fn`` to ``_set_layer_blend_state``.
    """
    from modules.renderer.src import utility_gpu_rasterizer as g_raster

    layer_image = Image.new("RGBA", (width, height), (128, 64, 32, 200))
    fn = lambda _l: layer_image
    monkeypatch.setattr(g_raster, "_resolve_pixels", fn)
    return fn


# ─── Pure-GL branch ────────────────────────────────────────────────────────


def test_normal_mode_sets_source_alpha_blend_factors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blend_func, _, _ = _mock_gl(monkeypatch, ext_available=False)
    textures_to_delete: list[int] = []
    g._set_layer_blend_state(_layer("normal"), (4, 4), textures_to_delete)
    blend_func.assert_called_once_with(g.GL_SRC_ALPHA, g.GL_ONE_MINUS_SRC_ALPHA)
    assert textures_to_delete == []


def test_multiply_mode_sets_dst_color_blend_factors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blend_func, _, _ = _mock_gl(monkeypatch, ext_available=True)
    textures_to_delete: list[int] = []
    g._set_layer_blend_state(_layer("multiply"), (4, 4), textures_to_delete)
    blend_func.assert_called_once_with(g.GL_DST_COLOR, g.GL_ZERO)
    assert textures_to_delete == []


def test_screen_mode_sets_one_minus_src_color_blend_factors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blend_func, _, _ = _mock_gl(monkeypatch, ext_available=True)
    textures_to_delete: list[int] = []
    g._set_layer_blend_state(_layer("screen"), (4, 4), textures_to_delete)
    blend_func.assert_called_once_with(g.GL_ONE_MINUS_SRC_COLOR, g.GL_SRC_COLOR)
    assert textures_to_delete == []


def test_unknown_mode_keeps_default_factors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blend_func, _, _ = _mock_gl(monkeypatch, ext_available=False)
    textures_to_delete: list[int] = []
    g._set_layer_blend_state(_layer("soft_light"), (4, 4), textures_to_delete)
    blend_func.assert_called_once_with(g.GL_SRC_ALPHA, g.GL_ONE_MINUS_SRC_ALPHA)
    assert textures_to_delete == []


# ─── Targeted CPU fallback branch (overlay / color_burn) ───────────────────


def test_overlay_without_extension_invokes_cpu_composite(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When GL_ARB_blend_func_extended is absent, overlay must CPU-composite.

    The mocked glReadPixels yields one opaque white frame; the layer resolves
    to a half-transparent pixel. The CPU composite runs
    ``blend_nonnormal(canvas, layer, "overlay")`` and the result is re-uploaded
    as a fresh texture that the layer draw binds.
    """
    blend_func, read_pixels, _ = _mock_gl(monkeypatch, ext_available=False)
    width, height = 4, 4
    layer = _layer("overlay")
    resolve_fn = _patch_pixels(monkeypatch, width, height)
    read_pixels.return_value = _make_fake_readback(width, height)

    calls: list[tuple[str, tuple[int, int]]] = []

    def _fake_blend(
        base: Image.Image, over: Image.Image, mode: str
    ) -> Image.Image:
        calls.append((mode, over.size))
        return Image.new("RGBA", over.size, (10, 20, 30, 255))

    monkeypatch.setattr(g, "blend_nonnormal", _fake_blend)
    uploaded: list[int] = []
    monkeypatch.setattr(
        g.RendererBlendHelper,
        "_upload_image_as_texture",
        lambda img, w, h: (uploaded.append(0x1234) or 0x1234),
    )

    textures_to_delete: list[int] = []
    g._set_layer_blend_state(
        layer, (width, height), textures_to_delete, resolve_fn=resolve_fn
    )

    assert calls == [("overlay", (width, height))]
    assert uploaded == [0x1234]
    assert textures_to_delete == [0x1234]
    blend_func.assert_called_once_with(g.GL_SRC_ALPHA, g.GL_ONE_MINUS_SRC_ALPHA)


def test_color_burn_with_extension_still_runs_targeted_cpu_composite(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Even when the extension is available the CPU composite is the fallback.

    The FBO fragment-shader pass is not yet wired; both overlay and
    color_burn take the targeted CPU path regardless of the extension
    presence. The extension probe is recorded so a future GL-side pass can
    key off it without touching the call site.
    """
    blend_func, read_pixels, _ = _mock_gl(monkeypatch, ext_available=True)
    width, height = 2, 2
    layer = _layer("color_burn")
    resolve_fn = _patch_pixels(monkeypatch, width, height)
    read_pixels.return_value = _make_fake_readback(width, height)

    calls: list[str] = []

    def _fake_blend(
        base: Image.Image, over: Image.Image, mode: str
    ) -> Image.Image:
        calls.append(mode)
        return Image.new("RGBA", over.size, (0, 0, 0, 255))

    monkeypatch.setattr(g, "blend_nonnormal", _fake_blend)
    monkeypatch.setattr(
        g.RendererBlendHelper,
        "_upload_image_as_texture",
        lambda img, w, h: 0x55,
    )

    textures_to_delete: list[int] = []
    g._set_layer_blend_state(
        layer, (width, height), textures_to_delete, resolve_fn=resolve_fn
    )

    assert calls == ["color_burn"]
    assert textures_to_delete == [0x55]
    blend_func.assert_called_once_with(g.GL_SRC_ALPHA, g.GL_ONE_MINUS_SRC_ALPHA)


def test_cpu_fallback_never_runs_for_gl_modes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """normal/multiply/screen must not touch the CPU composite at all."""
    blend_func, read_pixels, _ = _mock_gl(monkeypatch, ext_available=False)
    width, height = 4, 4
    read_pixels.return_value = _make_fake_readback(width, height)

    calls: list[str] = []
    monkeypatch.setattr(
        g,
        "blend_nonnormal",
        lambda b, o, m: calls.append(m) or Image.new("RGBA", o.size, (0, 0, 0, 255)),
    )

    textures_to_delete: list[int] = []
    for mode in ("normal", "multiply", "screen"):
        g._set_layer_blend_state(_layer(mode), (width, height), textures_to_delete)

    assert calls == []
    assert textures_to_delete == []
    assert blend_func.call_count == 3
    args_list = [c.args for c in blend_func.call_args_list]
    assert args_list == [
        (g.GL_SRC_ALPHA, g.GL_ONE_MINUS_SRC_ALPHA),
        (g.GL_DST_COLOR, g.GL_ZERO),
        (g.GL_ONE_MINUS_SRC_COLOR, g.GL_SRC_COLOR),
    ]


# ─── Extension probe behavior ───────────────────────────────────────────────


def test_probe_returns_false_when_gl_getstring_is_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A degraded GL surface (glGetString is None) reports no ARB support."""
    monkeypatch.setattr(g, "glGetString", None)
    assert g._gl_context_has_arb_blend_func_extended() is False


def test_probe_caches_the_extension_decision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The probe deduplicates its compute on the (version, extensions) key.

    ``_ext_cache`` is keyed on the GL version + extensions strings, so a
    second call with the same strings reuses the stored boolean instead of
    recomputing the ARB/GL-1.5 check. (The GL-string reads still happen —
    they are what build the key — so this is a compute-dedupe, not a
    read-dedupe; the pre-PR4 ``@lru_cache`` on the no-arg signature was a
    process-global staleness bug that this keyed store replaces.) The
    autouse fixture clears the cache before each test.
    """
    get_string = MagicMock(name="glGetString")

    # Use distinct sentinels so the mock's _side_effect can key on the
    # ``which`` argument regardless of whether the real GL constants are
    # usable ints or None (headless stub state).
    version_sentinel = object()
    exts_sentinel = object()
    monkeypatch.setattr(g, "GL_VERSION", version_sentinel)
    monkeypatch.setattr(g, "GL_EXTENSIONS", exts_sentinel)

    def _side_effect(which: Any) -> bytes:
        if which is version_sentinel:
            return b"3.3.0"
        if which is exts_sentinel:
            return b"GL_ARB_blend_func_extended GL_ARB_texture_float"
        return b""

    get_string.side_effect = _side_effect
    # The autouse fixture already cleared the cache; reset call count.
    g._ext_cache.clear()
    monkeypatch.setattr(g, "glGetString", get_string)

    assert g._gl_context_has_arb_blend_func_extended() is True
    # The first call populated the keyed store.
    assert "3.3.0|GL_ARB_blend_func_extended GL_ARB_texture_float" in g._ext_cache
    # A third call with the same strings is served from the stored boolean.
    assert g._gl_context_has_arb_blend_func_extended() is True
    assert "3.3.0|GL_ARB_blend_func_extended GL_ARB_texture_float" in g._ext_cache


def test_probe_without_arb_and_below_gl_1_5_reports_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A GL 1.4 context without the ARB extension reports no support."""
    get_string = MagicMock(name="glGetString")

    def _side_effect(which: Any) -> bytes:
        if which == g.GL_VERSION:
            return b"1.4.0"
        return b"GL_ARB_texture_float"

    get_string.side_effect = _side_effect
    g._ext_cache.clear()
    monkeypatch.setattr(g, "glGetString", get_string)

    assert g._gl_context_has_arb_blend_func_extended() is False


def test_probe_gl_1_5_core_reports_true_without_arb(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GL 1.5+ core provides the blend-extend factors; the probe reports it."""
    get_string = MagicMock(name="glGetString")

    def _side_effect(which: Any) -> bytes:
        if which == g.GL_VERSION:
            return b"1.5.0"
        return b""

    get_string.side_effect = _side_effect
    g._ext_cache.clear()
    monkeypatch.setattr(g, "glGetString", get_string)

    assert g._gl_context_has_arb_blend_func_extended() is True
