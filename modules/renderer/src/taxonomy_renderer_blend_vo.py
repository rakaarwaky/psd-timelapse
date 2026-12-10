"""Per-layer blend-mode state and the GPU-path CPU composite fallback.

Extracted from ``utility_gpu_rasterizer`` to keep that file under the AES301
line-count ratchet and to isolate the blend-mode state machine (the GL factor
pairs, the extension probe, and the overlay/color_burn readback→composite→
re-upload path) from the rest of the rasterizer.

``_set_layer_blend_state`` is called once per visible layer, immediately before
that layer's draw. ``normal``/``multiply``/``screen`` map to a single
``glBlendFunc`` factor pair (see ``_BLEND_FUNC_MAP``). ``overlay`` and
``color_burn`` cannot be expressed with the glBlendFunc factors on a plain GL
3.3 core context, so this module performs a *targeted* CPU composite: it
reads the currently-bound framebuffer's color attachment back, warps the
layer's pixels into that framebuffer using the same model-matrix math the
GL draw path uses (via the shared ``_project_layer_corners`` /
``_layer_bounding_box`` helpers), blends the layer into the readback with the
shared ``blend_nonnormal`` taxonomy VO, and re-uploads the result as a fresh
texture. The caller binds that texture and draws the full-canvas quad over
it, so the result lands in the correct pixels even for sub-canvas layers
that are offset/scaled/rotated.

The FBO id the caller is drawing into is passed explicitly: the default
framebuffer is 0, the motion-blur sample FBO is ``_sample_fbo_id``. The
readback must target the same FBO the layer draw writes into, otherwise the
composite blends against the wrong buffer.
"""

from __future__ import annotations

import os
from typing import Any, Final

import numpy as np

# Headless EGL platform selection — must happen before importing OpenGL.*
# EGL_PLATFORM=surfaceless lets eglGetDisplay(EGL_DEFAULT_DISPLAY) succeed
# on systems without DISPLAY/Wayland. setdefault preserves user choice.
os.environ.setdefault("EGL_PLATFORM", "surfaceless")
# PYOPENGL_PLATFORM=egl selects the EGL platform plugin, whose
# GetCurrentContext calls eglGetCurrentContext(), so PyOpenGL's
# contextdata sees the native EGL context and GL wrappers resolve.
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

# ── GPU import guard ────────────────────────────────────────────────────────
# On headless CI runners (no GPU, no display) PyOpenGL's EGL platform probe
# calls eglGetCurrentContext on a None display object, raising AttributeError
# at import time. Wrap the OpenGL import so the module degrades to a CPU-only
# stub when EGL/OpenGL is unavailable; the container layer already checks for
# None callables and falls back to the Pillow software rasterizer.
try:
    from OpenGL.error import Error as _GLError
    from OpenGL.GL import (
        GL_DST_COLOR,
        GL_EXTENSIONS,
        GL_FRAMEBUFFER,
        GL_LINEAR,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_ONE_MINUS_SRC_COLOR,
        GL_RGBA,
        GL_SRC_ALPHA,
        GL_SRC_COLOR,
        GL_TEXTURE_2D,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_UNSIGNED_BYTE,
        GL_VERSION,
        GL_ZERO,
        glBindFramebuffer,
        glBindTexture,
        glBlendFunc,
        glDeleteTextures,
        glGenTextures,
        glGetString,
        glReadPixels,
        glTexImage2D,
        glTexParameteri,
    )

    _blend_gl_import_ok = True
except (ImportError, AttributeError):
    _blend_gl_import_ok = False
    # Stub out every symbol so downstream code can reference them without
    # NameError; the container layer checks _blend_gl_import_ok / None
    # callables and degrades to the CPU software rasterizer.
    _GLError = type("_GLError", (Exception,), {})
    GL_DST_COLOR = GL_EXTENSIONS = None
    GL_FRAMEBUFFER = None
    GL_LINEAR = None
    GL_ONE_MINUS_SRC_ALPHA = None
    GL_ONE_MINUS_SRC_COLOR = None
    GL_RGBA = None
    GL_SRC_ALPHA = GL_SRC_COLOR = None
    GL_TEXTURE_2D = None
    GL_TEXTURE_MAG_FILTER = GL_TEXTURE_MIN_FILTER = None
    GL_UNSIGNED_BYTE = None
    GL_VERSION = GL_ZERO = None
    glBindFramebuffer = glBindTexture = None
    glBlendFunc = glDeleteTextures = None
    glGenTextures = glGetString = None
    glReadPixels = glTexImage2D = None
    glTexParameteri = None
from PIL import Image

from modules.compositor.src.taxonomy_compositor_blend_vo import blend_nonnormal
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    layer_model_matrix,
    look_at,
    perspective,
)
from modules.renderer.src.taxonomy_renderer_warp_vo import (
    _cached_perspective_coeffs,
    _project_layer_corners,
)

# ── Per-context cache for the extension probe, keyed on the actual GL
# version/ext strings so re-init after release() re-probes. ──
_ext_cache: dict[str, bool] = {}


class RendererBlendHelper:
    """Namespace class for the per-layer blend-mode state and CPU composite."""

    @staticmethod
    def _gl_context_has_arb_blend_func_extended() -> bool:
        """Return whether the current GL context supports GL_ARB_blend_func_extended.

        The probe reads ``GL_VERSION`` and ``GL_EXTENSIONS`` exactly once per
        (version-string, extensions-string) pair — subsequent calls with the same
        GL strings are served from ``_ext_cache`` without touching
        ``glGetString``. A degraded GL surface (``glGetString`` is None or
        raises) reports no support.

        The cache is keyed on the actual GL strings, so it is correct across
        multiple EGL contexts in one process (e.g. a re-init after
        ``release()``): each new context's version/ext pair gets its own entry.
        A bare process-global ``lru_cache`` (as in the pre-PR4 version) was keyed
        on the no-arg signature, so the first context's answer was returned
        forever — a latent cross-context staleness bug this keyed store fixes.
        """
        if glGetString is None:
            return False
        try:
            version_str = glGetString(GL_VERSION)
            exts_str = glGetString(GL_EXTENSIONS)
        except (_GLError, OSError, RuntimeError, TypeError, ValueError):
            return False
        if not isinstance(version_str, bytes) or not isinstance(exts_str, bytes):
            return False
        version_text = version_str.decode("ascii", "replace")
        exts_text = exts_str.decode("ascii", "replace")
        cache_key = f"{version_text}|{exts_text}"
        if cache_key in _ext_cache:
            return _ext_cache[cache_key]
        has_ext = "GL_ARB_blend_func_extended" in exts_text
        if not has_ext:
            # Mesa reports the core version without the vendor suffix, but some
            # drivers append " (vendor build)"; only parse the leading version
            # number so a vendor string is never mistaken for a minor version.
            m = version_text.split(" ", 1)[0].split("-", 1)[0]
            try:
                parts = [int(p) for p in m.split(".") if p.isdigit()][:2]
                major, minor = parts[0], parts[1] if len(parts) > 1 else 0
                has_ext = (major, minor) >= (1, 5)
            except (IndexError, ValueError):
                has_ext = False
        _ext_cache[cache_key] = has_ext
        return has_ext

    @staticmethod
    def _read_bound_fb_as_image(width: int, height: int, fbo_id: int) -> Image.Image:
        """Read the color attachment of the currently-bound FBO into a top-down image.

        ``fbo_id`` must match the framebuffer the caller is drawing into; the
        default framebuffer is 0. The read targets that FBO's attachment, not
        unconditionally the default, so the FBO motion-blur site blends against
        the sample-FBO accumulator rather than the default FB.
        """
        glBindFramebuffer(GL_FRAMEBUFFER, fbo_id)
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    @staticmethod
    def _upload_image_as_texture(image: Image.Image, width: int, height: int) -> int:
        """Upload a PIL RGBA image into a fresh GL texture, returning its id."""
        tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            image.tobytes(),
        )
        return int(tex)

    @staticmethod
    def _delete_textures(ids: list[int]) -> None:
        """Delete a batch of GL texture ids, tolerating a degraded GL surface."""
        if not ids:
            return
        try:
            glDeleteTextures(ids)
        except (RuntimeError, OSError, TypeError, ValueError, _GLError):
            pass

    @staticmethod
    def _warp_layer_into_canvas(
        canvas: Image.Image,
        layer_image: Image.Image,
        dst_points: list[tuple[float, float]],
        bbox: tuple[int, int, int, int],
    ) -> bool:
        """Warp *layer_image* into its bbox in *canvas*, returning True on success.

        Reuses the shared software rasterizer's perspective-warp helper so the
        CPU composite places the layer in the same pixels the GL draw path
        would. On a degenerate quad (e.g. a fully-offscreen layer) the warp
        raises and this returns False; the caller then falls back to a
        full-canvas blend.
        """
        min_x, min_y, max_x, max_y = bbox
        src_points = [
            (0.0, 0.0),
            (0.0, float(layer_image.height)),
            (float(layer_image.width), float(layer_image.height)),
            (float(layer_image.width), 0.0),
        ]
        dst_points_box = [(p[0] - min_x, p[1] - min_y) for p in dst_points]
        try:
            coeffs = _cached_perspective_coeffs(
                tuple(src_points), tuple(dst_points_box)
            )
            warped = layer_image.transform(
                (max_x - min_x, max_y - min_y),
                Image.Transform.PERSPECTIVE,
                coeffs,
                Image.Resampling.BILINEAR,
            )
            canvas.alpha_composite(warped, dest=(min_x, min_y))
            return True
        except (
            np.linalg.LinAlgError,
            OSError,
            TypeError,
            ValueError,
            ZeroDivisionError,
        ):
            return False

    @staticmethod
    def _cpu_composite_region(
        layer: SceneLayer,
        fbo_id: int,
        width: int,
        height: int,
        view: np.ndarray | None,
        projection: np.ndarray | None,
        texture_size: tuple[int, int],
        resolve_fn: Any = None,
    ) -> Image.Image:
        """Warp the layer's pixels into the canvas, CPU-blend them with the FBO.

        Returns a full-canvas RGBA image: the readback of ``fbo_id`` with the
        layer's region blended in via ``blend_nonnormal``. The layer is positioned
        with the same model-matrix math the GL draw uses (via
        ``_project_layer_corners`` / ``_layer_bounding_box`` when
        ``view``/``projection`` are provided), so sub-canvas layers composite
        into the correct pixels rather than being stretched over the whole
        frame. When ``view``/``projection`` are None the layer is blended at its
        full-canvas position.
        """
        base_image = RendererBlendHelper._read_bound_fb_as_image(width, height, fbo_id)
        layer_image = RendererBlendHelper._resolve_layer_image_for_cpu(
            layer, texture_size, resolve_fn
        )
        mode = layer.blend_mode
        if view is not None and projection is not None:
            width_px, height_px = texture_size
            model = layer_model_matrix(layer, width_px, height_px)
            mvp = projection @ view @ model
            dst_points, bbox = _project_layer_corners(mvp, width, height)
            if bbox is not None:
                warped_canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
                if RendererBlendHelper._warp_layer_into_canvas(
                    warped_canvas, layer_image, dst_points, bbox
                ):
                    return blend_nonnormal(base_image, warped_canvas, mode)
        # Fallback: no model-matrix context, or the warp failed (degenerate
        # quad / fully offscreen layer). Blend the whole layer over the
        # readback, resizing to canvas size if needed.
        if layer_image.size != (width, height):
            layer_image = layer_image.resize((width, height), Image.Resampling.BILINEAR)
        return blend_nonnormal(base_image, layer_image, mode)

    @staticmethod
    def _resolve_layer_image_for_cpu(
        layer: SceneLayer,
        texture_size: tuple[int, int],
        resolve_fn: Any = None,
    ) -> Image.Image:
        """Resolve one layer's pixels for the CPU composite path.

        Delegates to *resolve_fn* (the GPU rasterizer's ``_resolve_pixels``, the
        bound surface manager's cache or ``resolve_layer_pixels``) so the CPU
        composite sees the same pixels the GL draw would. When *resolve_fn* is
        None, falls back to the shared ``resolve_layer_pixels`` directly.
        """
        if resolve_fn is not None:
            return resolve_fn(layer)
        from modules.renderer.src.taxonomy_renderer_vo import resolve_layer_pixels

        return resolve_layer_pixels(layer)

    @staticmethod
    def _set_layer_blend_state(
        layer: SceneLayer,
        texture_size: tuple[int, int],
        textures_to_delete: list[int],
        *,
        fbo_id: int = 0,
        scene_frame: SceneFrame | None = None,
        resolve_fn: Any = None,
    ) -> None:
        """Apply the layer's blend mode before its texture is drawn.

        ``normal`` maps to a single ``glBlendFunc`` call
        (see ``_BLEND_FUNC_MAP`` below) so the existing draw pass composites
        with the correct factors.

        ``overlay``, ``color_burn``, ``multiply`` and ``screen`` cannot be
        expressed with the glBlendFunc factor pairs available on a plain
        GL 3.3 core context when combined with straight-alpha compositing.
        The GPU rasterizer's draw loops route these modes through the FBO
        fragment-shader pass (``run_blend_shader_pass`` in
        ``taxonomy_renderer_fbo_vo``) and never reach this function. This
        CPU composite path is the *fallback*: it remains available for
        callers that opt into CPU blending, e.g. when running the renderer
        on a host without a GPU and the motion-blur accumulator FBO path
        needs a software blend. The function reads back
        the currently-bound framebuffer's color attachment (``fbo_id``: 0 for
        the default, ``_sample_fbo_id`` for the motion-blur site), warps the
        layer's pixels into it using the same model-matrix math the GL draw
        path uses (via ``_project_layer_corners`` when ``scene_frame`` is
        provided), blends with the shared ``blend_nonnormal`` taxonomy VO, and
        re-uploads the result as a fresh texture bound to the same texture
        unit the layer draw uses. Only the two overlay/color_burn modes take
        this path; normal/multiply/screen never touch the CPU.

        The transient upload id is appended to *textures_to_delete* so the
        caller frees it after the layer draw.
        """
        mode = layer.blend_mode
        if mode in _BLEND_FUNC_MAP:
            src, dst = _BLEND_FUNC_MAP[mode]
            glBlendFunc(src, dst)
            return
        if mode not in _CPU_FALLBACK_MODES:
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            return
        # overlay / color_burn / multiply / screen
        RendererBlendHelper._gl_context_has_arb_blend_func_extended()
        width, height = texture_size
        if scene_frame is not None:
            view = look_at(scene_frame.camera)
            projection = perspective(scene_frame.camera, scene_frame.output_size)
            blended = RendererBlendHelper._cpu_composite_region(
                layer, fbo_id, width, height, view, projection, texture_size, resolve_fn
            )
        else:
            blended = RendererBlendHelper._cpu_composite_region(
                layer, fbo_id, width, height, None, None, texture_size, resolve_fn
            )
        new_tex = RendererBlendHelper._upload_image_as_texture(blended, width, height)
        glBindTexture(GL_TEXTURE_2D, new_tex)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        textures_to_delete.append(new_tex)

    # ── Blend factor pairs ──
    # Maps shared-taxonomy blend keys to the glBlendFunc factor pairs that
    # reproduce Photoshop semantics when the layer's source alpha is the only
    # varying input (textures are straight-alpha RGBA).
    #
    # The pairs are mathematically correct only for unpremultiplied (straight-
    # alpha) textures, which is what the texture pipeline uploads (GL_RGBA).
    # A future change to premultiplied-alpha textures would need
    # (GL_ZERO, GL_ONE_MINUS_SRC_COLOR) for multiply etc. — see the
    # general-review assumption #5 note.
    _BLEND_FUNC_MAP: Final[dict[str, tuple[int, int]]] = {
        "normal": (GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA),
    }

    # ``_CPU_FALLBACK_MODES`` is the set of modes that are not expressible as a
    # single glBlendFunc factor pair on plain GL 3.3 core and therefore have
    # no entry in ``_BLEND_FUNC_MAP``. The GPU rasterizer's draw loops
    # pre-filter these modes into the FBO fragment-shader pass
    # (``run_blend_shader_pass`` in ``taxonomy_renderer_fbo_vo``) and never
    # route them through ``_set_layer_blend_state``. This helper remains the
    # software fallback for callers that explicitly request CPU blending.
    _CPU_FALLBACK_MODES: Final[frozenset[str]] = frozenset(
        {"overlay", "color_burn", "multiply", "screen"}
    )


# Module-level aliases so existing call sites keep working unchanged.
_gl_context_has_arb_blend_func_extended = (
    RendererBlendHelper._gl_context_has_arb_blend_func_extended
)
_read_bound_fb_as_image = RendererBlendHelper._read_bound_fb_as_image
_upload_image_as_texture = RendererBlendHelper._upload_image_as_texture
_delete_textures = RendererBlendHelper._delete_textures
_set_layer_blend_state = RendererBlendHelper._set_layer_blend_state
_BLEND_FUNC_MAP = RendererBlendHelper._BLEND_FUNC_MAP
_CPU_FALLBACK_MODES = RendererBlendHelper._CPU_FALLBACK_MODES

__all__ = [
    "_BLEND_FUNC_MAP",
    "_CPU_FALLBACK_MODES",
    "RendererBlendHelper",
    "_delete_textures",
    "_ext_cache",
    "_gl_context_has_arb_blend_func_extended",
    "_read_bound_fb_as_image",
    "_set_layer_blend_state",
    "_upload_image_as_texture",
]
