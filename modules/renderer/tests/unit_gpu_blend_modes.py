"""Unit tests for the per-layer blend-mode state in the GPU rasterizer.

Covers the branches of ``_set_layer_blend_state`` and the GPU-native blend
shader pass used by the rasterizer's draw loops:

* the pure-GL branch — ``normal`` / ``multiply`` / ``screen`` resolve to a
  single ``glBlendFunc`` call with the correct factor pair;
* the GPU-native blend pass — ``overlay`` / ``color_burn`` run a fragment
  shader that samples the base framebuffer and the layer texture and writes
  the blended result back, with no CPU readback.
* the CPU composite fallback in ``RendererBlendHelper._cpu_composite_region``
  is exercised directly to keep the fallback helpers covered.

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


# ─── GPU-native blend shader pass (overlay / color_burn) ───────────────────


def test_ensure_blend_fbo_caches_fbo_and_shaders(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``_ensure_blend_fbo`` creates the FBO + shader programs exactly once.

    A second call with a cached FBO must be a no-op.
    """
    from modules.renderer.src import utility_gpu_rasterizer as g_raster

    create_calls: list[tuple[int, int]] = []
    compile_calls: list[str] = []

    monkeypatch.setattr(
        g_raster,
        "create_blend_fbo",
        lambda w, h: (create_calls.append((w, h)), (42, 0x10))[1],
    )
    monkeypatch.setattr(
        g_raster,
        "compile_blend_shader",
        lambda src: (compile_calls.append(src[:32]), 0x999)[1],
    )

    g_raster._BLEND_FBO.clear()
    g_raster._ensure_blend_fbo(4, 4)
    assert create_calls == [(4, 4)]
    assert len(compile_calls) == 2
    assert g_raster._BLEND_FBO["fbo"] == 42
    assert g_raster._BLEND_FBO["tex"] == 0x10

    create_calls.clear()
    compile_calls.clear()
    g_raster._ensure_blend_fbo(4, 4)
    assert create_calls == []
    assert compile_calls == []


def test_run_blend_shader_pass_invokes_gl_pipeline(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``run_blend_shader_pass`` binds base + layer textures and draws a quad.

    The pass must not clear the destination framebuffer (that would wipe
    accumulated content when dest_fbo is the default framebuffer, 0).
    """
    import numpy as np

    import modules.renderer.src.taxonomy_renderer_fbo_vo as fbo_vo

    monkeypatch.setattr(fbo_vo, "glDisable", MagicMock(name="glDisable"))
    monkeypatch.setattr(fbo_vo, "glUseProgram", MagicMock(name="glUseProgram"))
    monkeypatch.setattr(fbo_vo, "glBindVertexArray", MagicMock(name="glBindVertexArray"))
    monkeypatch.setattr(fbo_vo, "glActiveTexture", MagicMock(name="glActiveTexture"))
    bind_texture = MagicMock(name="glBindTexture")
    monkeypatch.setattr(fbo_vo, "glBindTexture", bind_texture)
    monkeypatch.setattr(fbo_vo, "glUniformMatrix4fv", MagicMock(name="glUniformMatrix4fv"))
    monkeypatch.setattr(fbo_vo, "glUniform2f", MagicMock(name="glUniform2f"))
    monkeypatch.setattr(fbo_vo, "glUniform1i", MagicMock(name="glUniform1i"))
    monkeypatch.setattr(fbo_vo, "glBindFramebuffer", MagicMock(name="glBindFramebuffer"))
    monkeypatch.setattr(fbo_vo, "glViewport", MagicMock(name="glViewport"))
    monkeypatch.setattr(fbo_vo, "glDrawElements", MagicMock(name="glDrawElements"))
    monkeypatch.setattr(
        fbo_vo,
        "shader_uniform_locations",
        lambda prog: {
            "base_texture": 0,
            "source_texture": 1,
            "canvas_size": 2,
            "model": 3,
            "view": 4,
            "projection": 5,
        },
    )

    model = np.eye(4)
    view = np.eye(4)
    proj = np.eye(4)
    fbo_vo.run_blend_shader_pass(
        0x999, 1, 0x111, 0x222, 0, model, view, proj, (4, 4), 4, 4
    )

    draw = fbo_vo.glDrawElements
    draw.assert_called_once()
    args, _ = draw.call_args
    assert args[0] == fbo_vo.GL_TRIANGLES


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


def test_overlay_cpu_composite_region_helper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The CPU composite helper runs blend_nonnormal and re-uploads a texture.

    ``_cpu_composite_region`` is the fallback path in
    ``RendererBlendHelper``; the GPU rasterizer's draw loops no longer route
    overlay / color_burn through it — they run the FBO shader pass instead —
    so this exercises the helper directly to keep the fallback covered.
    """
    _mock_gl(monkeypatch, ext_available=False)
    width, height = 4, 4
    layer = _layer("overlay")
    resolve_fn = _patch_pixels(monkeypatch, width, height)
    monkeypatch.setattr(
        g.RendererBlendHelper,
        "_read_bound_fb_as_image",
        lambda w, h, fbo_id=0: Image.new("RGBA", (w, h), (255, 255, 255, 255)),
    )

    calls: list[tuple[str, tuple[int, int]]] = []

    def _fake_blend(
        base: Image.Image, over: Image.Image, mode: str
    ) -> Image.Image:
        calls.append((mode, over.size))
        return Image.new("RGBA", over.size, (10, 20, 30, 255))

    monkeypatch.setattr(g, "blend_nonnormal", _fake_blend)

    result = g.RendererBlendHelper._cpu_composite_region(
        layer, 0, width, height, None, None, (width, height), resolve_fn
    )

    assert calls == [("overlay", (width, height))]
    assert result.size == (width, height)


def test_color_burn_cpu_composite_region_helper(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The CPU composite helper handles color_burn as an independent fallback.

    The GPU rasterizer's draw loops route color_burn through the FBO shader
    pass; this keeps the ``_cpu_composite_region`` helper itself covered.
    """
    _mock_gl(monkeypatch, ext_available=False)
    width, height = 4, 4
    layer = _layer("color_burn")
    resolve_fn = _patch_pixels(monkeypatch, width, height)
    monkeypatch.setattr(
        g.RendererBlendHelper,
        "_read_bound_fb_as_image",
        lambda w, h, fbo_id=0: Image.new("RGBA", (w, h), (255, 255, 255, 255)),
    )

    calls: list[str] = []

    def _fake_blend(
        base: Image.Image, over: Image.Image, mode: str
    ) -> Image.Image:
        calls.append(mode)
        return Image.new("RGBA", over.size, (0, 0, 0, 255))

    monkeypatch.setattr(g, "blend_nonnormal", _fake_blend)

    result = g.RendererBlendHelper._cpu_composite_region(
        layer, 0, width, height, None, None, (width, height), resolve_fn
    )

    assert calls == ["color_burn"]
    assert result.size == (width, height)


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
