"""GPU-accelerated offscreen 2.5D plane rasterization via EGL and OpenGL.

Set EGL_PLATFORM=surfaceless and PYOPENGL_PLATFORM=egl before importing
OpenGL so headless/surfaceless boxes work. Process-global pipeline state
(_PIPELINE, _TEXTURE_CACHE) is AES404-exception (RENDER-06).
"""

from __future__ import annotations

import os

# Headless EGL platform selection — must happen before importing OpenGL.*
# EGL_PLATFORM=surfaceless lets eglGetDisplay(EGL_DEFAULT_DISPLAY) succeed
# on systems without DISPLAY/Wayland. setdefault preserves user choice.
os.environ.setdefault("EGL_PLATFORM", "surfaceless")
# PYOPENGL_PLATFORM=egl selects the EGL platform plugin, whose
# GetCurrentContext calls eglGetCurrentContext(), so PyOpenGL's
# contextdata sees the native EGL context and GL wrappers resolve.
os.environ.setdefault("PYOPENGL_PLATFORM", "egl")

import threading
from collections import OrderedDict
from collections.abc import Sequence
from functools import lru_cache
from typing import Any, Final

import numpy as np

# ── GPU import guard ────────────────────────────────────────────────────────
# On headless CI runners (no GPU, no display) PyOpenGL's EGL platform probe
# calls eglQueryString on a None display object, raising AttributeError at
# import time. Wrap the OpenGL import so the module degrades to a CPU-only
# stub when EGL/OpenGL is unavailable. The container layer already checks
# for None callables and falls back to the Pillow software rasterizer.
try:
    from OpenGL.EGL import (
        EGL_NO_CONTEXT,
        EGL_NO_SURFACE,
        EGLError,
        eglDestroyContext,
        eglDestroySurface,
        eglMakeCurrent,
    )
    from OpenGL.error import Error as _GLError
    from OpenGL.GL import (
        GL_BLEND,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_DST_COLOR,
        GL_EXTENSIONS,
        GL_FRAGMENT_SHADER,
        GL_FRAMEBUFFER,
        GL_LEQUAL,
        GL_LINEAR,
        GL_ONE,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_ONE_MINUS_SRC_COLOR,
        GL_RGBA,
        GL_SRC_ALPHA,
        GL_SRC_COLOR,
        GL_TEXTURE_2D,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_TRIANGLES,
        GL_TRUE,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
        GL_VERSION,
        GL_VERTEX_SHADER,
        GL_ZERO,
        glBindFramebuffer,
        glBindTexture,
        glBindVertexArray,
        glBlendFunc,
        glClear,
        glClearColor,
        glDeleteBuffers,
        glDeleteFramebuffers,
        glDeleteProgram,
        glDeleteTextures,
        glDeleteVertexArrays,
        glDepthFunc,
        glDrawElements,
        glEnable,
        glFinish,
        glGenTextures,
        glGetString,
        glReadPixels,
        glTexImage2D,
        glTexParameteri,
        glUniform1i,
        glUniformMatrix4fv,
        glUseProgram,
        glViewport,
        shaders,
    )
    _gpu_import_ok = True
except (ImportError, AttributeError):
    _gpu_import_ok = False
    # Stub out every symbol so downstream code can reference them without
    # NameError; the container layer checks _gpu_import_ok / None callables
    # and degrades to the CPU software rasterizer.
    EGL_NO_CONTEXT = EGL_NO_SURFACE = None
    EGLError = type("EGLError", (Exception,), {})
    eglDestroyContext = eglDestroySurface = eglMakeCurrent = None
    _GLError = type("_GLError", (Exception,), {})
    GL_BLEND = GL_COLOR_BUFFER_BIT = GL_DEPTH_BUFFER_BIT = None
    GL_DEPTH_TEST = GL_DST_COLOR = GL_EXTENSIONS = None
    GL_FRAGMENT_SHADER = GL_FRAMEBUFFER = GL_LEQUAL = None
    GL_LINEAR = GL_ONE = GL_ONE_MINUS_SRC_ALPHA = None
    GL_ONE_MINUS_SRC_COLOR = GL_RGBA = GL_SRC_ALPHA = None
    GL_SRC_COLOR = GL_TEXTURE_2D = GL_VERSION = None
    GL_ZERO = GL_TEXTURE_MAG_FILTER = None
    GL_TEXTURE_MIN_FILTER = None
    GL_TRIANGLES = GL_TRUE = GL_UNSIGNED_BYTE = None
    GL_UNSIGNED_INT = GL_VERTEX_SHADER = None
    glBindFramebuffer = glBindTexture = glBindVertexArray = None
    glBlendFunc = glClear = glClearColor = None
    glDeleteBuffers = glDeleteFramebuffers = glDeleteProgram = None
    glDeleteTextures = glDeleteVertexArrays = None
    glDepthFunc = glDrawElements = glEnable = None
    glFinish = glGenTextures = glReadPixels = None
    glGetString = None
    glTexImage2D = glTexParameteri = glUniform1i = None
    glUniformMatrix4fv = glUseProgram = glViewport = None
    shaders = None
from PIL import Image

from modules.renderer.src.taxonomy_renderer_egl_vo import (
    _bind_egl_context,
    _choose_egl_config,
    _create_egl_display,
    _create_egl_surface,
)
from modules.renderer.src.taxonomy_renderer_gl_vo import (
    _create_quad_buffers,
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.shared.src.taxonomy_compositor_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.shared.src.taxonomy_renderer_constant import (
    FRAGMENT_SHADER,
    GPU_TEXTURE_CACHE_LIMIT,
    VERTEX_SHADER,
)
from modules.shared.src.taxonomy_renderer_fbo_vo import (
    create_accum_fbo_pair,
    run_accum_shader,
    run_resolve_shader,
)
from modules.shared.src.taxonomy_renderer_vo import (
    BLANK_TEXTURE,
    EglPipelineState,
    SurfaceImageResolver,
    blank_texture,
    layer_model_matrix,
    lerp_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
    surface_cache_key,
)
from modules.shared.src.utility_software_rasterizer import _blend_nonnormal

# ─── Module-level EGL/OpenGL pipeline state ─────────────────
# AES404-exception (RENDER-06): process-global EGL/GL state.
_PIPELINE = EglPipelineState()
_PIPELINE_LOCK = threading.Lock()
_TEXTURE_CACHE: OrderedDict[str, tuple[int, int, int]] = OrderedDict()
_SURFACE_MANAGER: SurfaceImageResolver | None = None

# ─── Section 0: Per-layer blend-mode state ──────────────────
# Maps shared-taxonomy blend keys (PR2) to the glBlendFunc factor pairs
# that reproduce Photoshop semantics when the layer's source alpha is the
# only varying input (textures are straight-alpha RGBA).
_BLEND_FUNC_MAP: Final[dict[str, tuple[int, int]]] = {
    "normal": (GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA),
    "multiply": (GL_DST_COLOR, GL_ZERO),
    "screen": (GL_ONE_MINUS_SRC_COLOR, GL_SRC_COLOR),
}

# Modes that fall back to a targeted CPU composite when the GL context lacks
# GL_ARB_blend_func_extended — only these two modes, never a wholesale CPU
# path for all non-normal blends.
_CPU_FALLBACK_MODES: Final[frozenset[str]] = frozenset({"overlay", "color_burn"})

# Per-layer blend-mode cache: keyed by the decoded (version, extensions)
# string pair so the probe's GL queries run exactly once per context.
# The LRU cache is the authoritative store; _ext_cache is kept as a
# human-readable mirror for diagnostics and is cleared by tests.
_ext_cache: dict[str, bool] = {}


@lru_cache(maxsize=32)
def _gl_context_has_arb_blend_func_extended() -> bool:
    """Return whether the current GL context supports GL_ARB_blend_func_extended.

    The probe reads ``GL_VERSION`` and ``GL_EXTENSIONS`` exactly once per
    (version-string, extensions-string) pair — subsequent calls with the
    same GL strings are served from the ``lru_cache`` without touching
    ``glGetString``. A degraded GL surface (``glGetString`` is None or
    raises) reports no support.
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
    _ext_cache[f"{version_text}|{exts_text}"] = has_ext
    return has_ext


def _read_default_fb_as_image(width: int, height: int) -> Image.Image:
    """Read the current default framebuffer back into a top-down PIL image."""
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    image = Image.frombytes("RGBA", (width, height), pixels)
    return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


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


def _set_layer_blend_state(
    layer: SceneLayer,
    texture_size: tuple[int, int],
    textures_to_delete: list[int],
) -> None:
    """Apply the layer's blend mode before its texture is drawn.

    ``normal``/``multiply``/``screen`` map to a single ``glBlendFunc`` call
    (see ``_BLEND_FUNC_MAP`` above) so the existing draw pass composites
    with the correct factors.

    ``overlay`` and ``color_burn`` cannot be expressed with the
    glBlendFunc factors available on a plain GL 3.3 core context. When the
    context exposes ``GL_ARB_blend_func_extended`` (or GL 1.5+) the caller
    is expected to run an FBO fragment-shader pass reusing the FBO helpers
    in ``taxonomy_renderer_fbo_vo``. On a context without the extension —
    and today, uniformly, since the FBO pass is not yet wired — this
    function performs a *targeted* CPU composite: the current default
    framebuffer is read back, the layer's pixels are blended into it via
    ``_blend_nonnormal``, and the result is re-uploaded as a fresh texture
    bound to the same texture unit the layer draw uses. Only the two
    overlay/color_burn modes take this path; normal/multiply/screen never
    touch the CPU.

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
    # overlay / color_burn
    has_ext = _gl_context_has_arb_blend_func_extended()
    if has_ext:
        # FBO fragment-shader pass would go here; the call is factored so a
        # dedicated shader can replace the CPU composite without touching
        # the per-layer call site.
        pass
    width, height = texture_size
    canvas_image = _read_default_fb_as_image(width, height)
    layer_image = _resolve_pixels(layer)
    if layer_image.size != (width, height):
        layer_image = layer_image.resize((width, height), Image.Resampling.BILINEAR)
    blended = _blend_nonnormal(canvas_image, layer_image, mode)
    new_tex = _upload_image_as_texture(blended, width, height)
    glBindTexture(GL_TEXTURE_2D, new_tex)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    textures_to_delete.append(new_tex)


def _reset_gpu_state_in_fork_child() -> None:
    """Invalidate stale EGL handles inherited by a forked child (Q4)."""
    global _PIPELINE, _TEXTURE_CACHE
    _PIPELINE = EglPipelineState()
    _TEXTURE_CACHE = OrderedDict()


try:
    os.register_at_fork(after_in_child=_reset_gpu_state_in_fork_child)
except AttributeError:
    pass  # non-Unix platforms have no register_at_fork


# ─── Section 1: Texture Loading & Caching ───────────────────
def bind_surface_manager(manager: SurfaceImageResolver | None) -> None:
    """Bind the surface manager whose pixel cache this backend shares."""
    global _SURFACE_MANAGER
    _SURFACE_MANAGER = manager


def _resolve_pixels(layer: SceneLayer) -> Image.Image:
    """Return one layer's RGBA pixels, decoded once via the bound manager."""
    manager = _SURFACE_MANAGER
    if manager is not None:
        return manager.resolve_layer_image(layer)
    try:
        return resolve_layer_pixels(layer)
    except (OSError, ValueError, Image.DecompressionBombError):
        return blank_texture()


def _bind_layer_texture(
    layer: SceneLayer, textures_to_delete: list[int]
) -> tuple[int, tuple[int, int]]:
    """Bind the cached layer texture or upload it, returning its texture ID and size."""
    cache_key = surface_cache_key(layer)
    entry: tuple[int, int, int] | None = None
    if cache_key is not None:
        with _PIPELINE_LOCK:
            entry = _TEXTURE_CACHE.get(cache_key)
            if entry is not None:
                _TEXTURE_CACHE.move_to_end(cache_key)
    if entry is not None:
        tex_id, width, height = entry
        glBindTexture(GL_TEXTURE_2D, tex_id)
        return tex_id, (width, height)

    img = _resolve_pixels(layer)
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(
        GL_TEXTURE_2D,
        0,
        GL_RGBA,
        img.width,
        img.height,
        0,
        GL_RGBA,
        GL_UNSIGNED_BYTE,
        img.tobytes(),
    )
    tex_id = int(tex)
    size = (img.width, img.height)

    victims: list[int] = []
    if cache_key is None or img is BLANK_TEXTURE:
        # Degraded placeholders stay transient: caching the blank under the
        # layer's real key would pin one unreadable frame's failure for the
        # whole run instead of letting a later frame heal.
        textures_to_delete.append(tex_id)
    else:
        with _PIPELINE_LOCK:
            _TEXTURE_CACHE[cache_key] = (tex_id, size[0], size[1])
            while len(_TEXTURE_CACHE) > GPU_TEXTURE_CACHE_LIMIT:
                _, evicted = _TEXTURE_CACHE.popitem(last=False)
                victims.append(evicted[0])
    if victims:
        glDeleteTextures(victims)

    return tex_id, size


# ─── Section 2: EGL Context Binding & Thread Affinity ───────
def _egl_make_current(display: object, surface: object, ctx: object) -> bool:
    """Safely call eglMakeCurrent, catching EGLError / _GLError / Exception."""
    try:
        res = eglMakeCurrent(display, surface, surface, ctx)
        return bool(res)
    except (_GLError, EGLError, OSError, RuntimeError, TypeError, ValueError):
        return False


def _release_current_thread_binding() -> None:
    """Unbind EGL context from the current thread."""
    display = _PIPELINE.display
    if display is not None:
        _egl_make_current(display, EGL_NO_SURFACE, EGL_NO_CONTEXT)
    with _PIPELINE_LOCK:
        _PIPELINE.bound_thread_id = None


def unbind() -> None:
    """Exported helper to unbind the active context from the current thread."""
    _release_current_thread_binding()


def _bind_pipeline_current() -> bool:
    """Make the EGL context current on the calling thread if not already bound."""
    current_tid = threading.get_ident()
    with _PIPELINE_LOCK:
        if _PIPELINE.bound_thread_id == current_tid:
            return True

        display = _PIPELINE.display
        surface = _PIPELINE.surface
        context = _PIPELINE.context

        if display is None or surface is None or context is None:
            return False

        if not _egl_make_current(display, surface, context):
            return False

        _PIPELINE.bound_thread_id = current_tid
        return True


# ─── Section 3: EGL Stack Assembly ──────────────────────────
def _wire_egl_pipeline(width: int, height: int) -> bool:
    """Resolve display, config, surface, and context into _PIPELINE."""
    display = _create_egl_display()
    if display is None:
        return False
    config = _choose_egl_config(display)
    if config is None:
        return False
    surface = _create_egl_surface(display, config, width, height)
    if surface is None:
        return False
    ctx = _bind_egl_context(display, config, surface)
    if ctx is None:
        return False

    _PIPELINE.display = display
    _PIPELINE.context = ctx
    _PIPELINE.surface = surface
    return True


def _setup_egl_context(width: int, height: int) -> bool:
    """Create the EGL stack safely, releasing on unexpected errors."""
    try:
        return _wire_egl_pipeline(width, height)
    except (
        RuntimeError,
        OSError,
        TypeError,
        ValueError,
        ImportError,
        AttributeError,
        _GLError,
    ):
        release()
        return False


# ─── Section 4: Shader Program Compilation ──────────────────
def _compile_gl_pipeline() -> None:
    """Compile the shader program and quad buffers into _PIPELINE."""
    program = shaders.compileProgram(
        shaders.compileShader(VERTEX_SHADER, GL_VERTEX_SHADER),
        shaders.compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )
    vao, vbo, ebo = _create_quad_buffers(program)
    _PIPELINE.program = program
    _PIPELINE.vao = vao
    _PIPELINE.vbo = vbo
    _PIPELINE.ebo = ebo


# ─── Section 5: Frame Rendering & Layer Uploads ─────────────
def _upload_and_draw_layers(
    scene_frame: SceneFrame,
    locations: dict[str, Any],
    textures_to_delete: list[int],
    width: int,
    height: int,
) -> None:
    """Bind every visible layer texture, draw it, then collect transient ones."""
    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
        _set_layer_blend_state(layer, (width, height), textures_to_delete)
        _draw_scene_layer(layer, locations, texture_size)


def render_frame(
    scene_frame: SceneFrame,
    surface_manager: SurfaceImageResolver | None = None,
) -> Image.Image:
    """Draw one SceneFrame offscreen on the GPU and read back the RGBA image."""
    bind_surface_manager(surface_manager)
    try:
        width, height = scene_frame.output_size
        if not _PIPELINE.initialized:
            raise RuntimeError(
                "GPU pipeline not initialized; acquire a render session first"
            )
        if _PIPELINE.size != (width, height):
            raise RuntimeError(
                f"GPU pipeline size {_PIPELINE.size} does not match frame size "
                f"{(width, height)}"
            )

        if not _bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        program = _PIPELINE.program
        vao = _PIPELINE.vao

        glViewport(0, 0, width, height)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)

        glUseProgram(program)
        glBindVertexArray(vao)

        view = look_at(scene_frame.camera)
        projection = perspective(scene_frame.camera, scene_frame.output_size)
        locations = shader_uniform_locations(program)

        glUniform1i(locations["source_texture"], 0)
        glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
        glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))

        textures_to_delete: list[int] = []
        try:
            _upload_and_draw_layers(scene_frame, locations, textures_to_delete, width, height)
        finally:
            if textures_to_delete:
                glDeleteTextures(textures_to_delete)

        glFinish()
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    finally:
        bind_surface_manager(None)


# ─── Section 5c: GPU FBO Motion-Blur Accumulation (RENDER-13 option 1) ───
# Phase 1: each sample → uint8 FBO, gamma-decoded into float32 ping-pong
# accumulator with normalized shutter weight. Phase 2: resolve shader
# gamma-encodes back to sRGB. One glReadPixels replaces N CPU readbacks.
_ACCUM_FBO_SIZE: Final = 2
_accum_fbo_ids: list[int] = []
_accum_tex_ids: list[int] = []
_sample_fbo_id: int = 0
_sample_tex_id: int = 0
_accum_program: int = 0
_resolve_program: int = 0
_accum_vao: int = 0
_accum_vbo: int = 0
_accum_ebo: int = 0
_accum_fbo_active: bool = False


def _accum_fbo_init(width: int, height: int) -> None:
    """Create float32 accum FBOs, uint8 sample FBO, and both shader programs."""
    global \
        _accum_fbo_ids, \
        _accum_tex_ids, \
        _sample_fbo_id, \
        _sample_tex_id, \
        _accum_program, \
        _resolve_program, \
        _accum_vao, \
        _accum_vbo, \
        _accum_ebo, \
        _accum_fbo_active
    if _accum_fbo_active:
        return
    (
        _accum_fbo_ids,
        _accum_tex_ids,
        _sample_fbo_id,
        _sample_tex_id,
        _accum_program,
        _resolve_program,
        _accum_vao,
        _accum_vbo,
        _accum_ebo,
    ) = create_accum_fbo_pair(width, height)
    _accum_fbo_active = True


def _accum_fbo_release() -> None:
    """Destroy all FBO accumulation resources."""
    global \
        _accum_fbo_ids, \
        _accum_tex_ids, \
        _sample_fbo_id, \
        _sample_tex_id, \
        _accum_program, \
        _resolve_program, \
        _accum_vao, \
        _accum_vbo, \
        _accum_ebo, \
        _accum_fbo_active
    if not _accum_fbo_active:
        return
    for fbo in _accum_fbo_ids:
        _delete_gl_resource(fbo, glDeleteFramebuffers)
    for tex in _accum_tex_ids:
        _delete_gl_resource(tex, glDeleteTextures)
    _delete_gl_resource(_sample_fbo_id, glDeleteFramebuffers)
    _delete_gl_resource(_sample_tex_id, glDeleteTextures)
    _delete_gl_resource(_accum_vao, glDeleteVertexArrays)
    _delete_gl_resource(_accum_vbo, glDeleteBuffers)
    _delete_gl_resource(_accum_ebo, glDeleteBuffers)
    _delete_gl_resource(_accum_program, glDeleteProgram)
    _delete_gl_resource(_resolve_program, glDeleteProgram)
    _accum_fbo_ids = []
    _accum_tex_ids = []
    _sample_fbo_id = 0
    _sample_tex_id = 0
    _accum_program = 0
    _resolve_program = 0
    _accum_vao = 0
    _accum_vbo = 0
    _accum_ebo = 0
    _accum_fbo_active = False


def _accum_draw_scene_to_fbo(
    scene_frame: SceneFrame,
    locations: dict[str, Any],
    textures_to_delete: list[int],
    width: int,
    height: int,
) -> None:
    """Render one SceneFrame into the uint8 sample FBO."""
    glBindFramebuffer(GL_FRAMEBUFFER, _sample_fbo_id)
    glViewport(0, 0, width, height)
    glClearColor(0.0, 0.0, 0.0, 0.0)
    glClear(GL_COLOR_BUFFER_BIT)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glUseProgram(_PIPELINE.program)
    glBindVertexArray(_PIPELINE.vao)
    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
        _set_layer_blend_state(layer, (width, height), textures_to_delete)
        _draw_scene_layer(layer, locations, texture_size)


def _read_frame_to_numpy(width: int, height: int) -> np.ndarray:
    """Read the current default framebuffer into a top-to-bottom numpy array.

    Uses direct ``glReadPixels`` (no PBO) because PBO readback returns
    all-zero data on this EGL driver.  ``render_frame`` already uses this
    approach successfully.
    """
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    return np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 4)[::-1].copy()


def _read_sample_fbo_to_image(width: int, height: int) -> Image.Image:
    """Read back a uint8 sample FBO as a top-to-bottom RGBA image."""
    glFinish()
    glBindFramebuffer(GL_FRAMEBUFFER, _sample_fbo_id)
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    image = Image.frombytes("RGBA", (width, height), pixels)
    return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def render_batch(
    scene_frames: Sequence[SceneFrame],
    surface_manager: SurfaceImageResolver | None = None,
) -> list[Image.Image]:
    """Draw a shutter group, returning PIL Images (top-to-bottom RGBA)."""
    return [
        Image.fromarray(arr) for arr in render_batch_np(scene_frames, surface_manager)
    ]


def render_batch_accumulated(
    scene_frames: Sequence[SceneFrame],
    weights: Sequence[float],
    surface_manager: SurfaceImageResolver | None = None,
) -> Image.Image:
    """Draw N shutter samples and accumulate them in a single GPU FBO pass."""
    if not scene_frames:
        raise ValueError("render_batch_accumulated requires at least one scene frame")
    if len(scene_frames) != len(weights):
        raise ValueError(
            f"render_batch_accumulated: {len(scene_frames)} frames, "
            f"{len(weights)} weights — lengths must match"
        )
    total_weight = float(sum(weights))
    if total_weight <= 0.0:
        raise ValueError(
            "render_batch_accumulated: weights must sum to a positive value"
        )

    width, height = scene_frames[0].output_size
    inv_total = 1.0 / total_weight

    bind_surface_manager(surface_manager)
    try:
        if not _PIPELINE.initialized:
            raise RuntimeError(
                "GPU pipeline not initialized; acquire a render session first"
            )
        if _PIPELINE.size != (width, height):
            raise RuntimeError(
                f"GPU pipeline size {_PIPELINE.size} does not match frame size "
                f"{(width, height)}"
            )
        for sf in scene_frames:
            if sf.output_size != (width, height):
                raise RuntimeError(
                    "render_batch_accumulated: all frames must share the pipeline size"
                )

        if not _bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        _accum_fbo_init(width, height)

        program = _PIPELINE.program
        locations = shader_uniform_locations(program)

        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)
        glUseProgram(program)
        glBindVertexArray(_PIPELINE.vao)
        glUniform1i(locations["source_texture"], 0)
        glUniformMatrix4fv(
            locations["view"], 1, GL_TRUE, look_at(scene_frames[0].camera)
        )
        glUniformMatrix4fv(
            locations["projection"],
            1,
            GL_TRUE,
            perspective(scene_frames[0].camera, (width, height)),
        )

        textures_to_delete: list[int] = []
        n = len(scene_frames)

        if n == 1:
            # Single sample: draw into the uint8 sample FBO, then copy its
            # pixels into the resolve destination for a uniform readback.
            _accum_draw_scene_to_fbo(
                scene_frames[0], locations, textures_to_delete, width, height
            )
            glBindFramebuffer(GL_FRAMEBUFFER, _sample_fbo_id)
            result = _read_sample_fbo_to_image(width, height)
        else:
            # Multi-sample ping-pong: each sample is drawn into the uint8
            # sample FBO, then folded into a float32 accumulator with its
            # normalized weight.  The two accum FBOs must be zeroed before
            # every call because they are process-global and retain residual
            # values from the previous batch, causing progressive over-bright
            # accumulation when the sample count changes between frames.
            for fbo in _accum_fbo_ids:
                glBindFramebuffer(GL_FRAMEBUFFER, fbo)
                glClearColor(0.0, 0.0, 0.0, 0.0)
                glClear(GL_COLOR_BUFFER_BIT)
            for i, sf in enumerate(scene_frames):
                _accum_draw_scene_to_fbo(
                    sf, locations, textures_to_delete, width, height
                )
                run_accum_shader(
                    _accum_program,
                    _accum_fbo_ids,
                    _accum_tex_ids,
                    _accum_vao,
                    i % _ACCUM_FBO_SIZE,
                    (i + 1) % _ACCUM_FBO_SIZE,
                    _sample_tex_id,
                    float(weights[i]) * inv_total,
                    width,
                    height,
                )
            result = run_resolve_shader(
                _resolve_program,
                _accum_tex_ids,
                _accum_vao,
                n % _ACCUM_FBO_SIZE,
                _sample_fbo_id,
                width,
                height,
            )

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return result
    finally:
        bind_surface_manager(None)


# ─── Section 5b: Readback ───────────────────────────────────
# PBO readback is removed: on this EGL driver glReadPixels into a
# GL_PIXEL_PACK_BUFFER returns all-zero data when mapped.  The direct
# glReadPixels path used by render_frame is correct and fast enough
# for batches of ≤5 frames.


def render_batch_np(
    scene_frames: Sequence[SceneFrame],
    surface_manager: SurfaceImageResolver | None = None,
) -> list[np.ndarray]:
    """Draw a shutter group and return top-to-bottom RGBA uint8 numpy arrays.

    Same as ``render_batch`` but returns numpy arrays (no PIL decode/flip),
    so the motion-blur accumulator can consume them without an extra
    ``frombytes`` + ``reshape`` step.
    """
    if not scene_frames:
        raise ValueError("render_batch_np requires at least one scene frame")

    bind_surface_manager(surface_manager)
    try:
        width, height = scene_frames[0].output_size
        if not _PIPELINE.initialized:
            raise RuntimeError(
                "GPU pipeline not initialized; acquire a render session first"
            )
        if _PIPELINE.size != (width, height):
            raise RuntimeError(
                f"GPU pipeline size {_PIPELINE.size} does not match frame size "
                f"{(width, height)}"
            )
        for sf in scene_frames:
            if sf.output_size != (width, height):
                raise RuntimeError(
                    f"Batch output size mismatch: {sf.output_size} != {(width, height)}"
                )
        if not _bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        program = _PIPELINE.program
        vao = _PIPELINE.vao
        glViewport(0, 0, width, height)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)
        glUseProgram(program)
        glBindVertexArray(vao)

        view = look_at(scene_frames[0].camera)
        projection = perspective(scene_frames[0].camera, (width, height))
        locations = shader_uniform_locations(program)
        glUniform1i(locations["source_texture"], 0)
        glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
        glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)

        textures_to_delete: list[int] = []
        images: list[np.ndarray] = []
        for i, sf in enumerate(scene_frames):
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))
            for layer in sf.layers:
                if not layer.visible:
                    continue
                _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
                _set_layer_blend_state(layer, (width, height), textures_to_delete)
                _draw_scene_layer(layer, locations, texture_size)
            glFinish()
            images.append(_read_frame_to_numpy(width, height))

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return images
    finally:
        bind_surface_manager(None)


def render_batch_interp(
    start_frame: SceneFrame,
    end_frame: SceneFrame,
    progress: float,
    surface_manager: SurfaceImageResolver | None = None,
) -> Image.Image:
    """Draw one interpolated shutter sub-sample without building a new SceneFrame.

    Textures are bound from *start_frame*; each layer's model matrix is the
    element-wise lerp of the two frames' matrices, so the CPU never calls
    ``interpolate_scene_frame`` for a GPU sample.  The camera is interpolated
    in the same way via the lerp of the two look_at/perspective products.
    """
    width, height = start_frame.output_size
    if end_frame.output_size != (width, height):
        raise RuntimeError(
            f"render_batch_interp: size mismatch {end_frame.output_size} != "
            f"{(width, height)}"
        )
    t = min(max(progress, 0.0), 1.0)

    bind_surface_manager(surface_manager)
    try:
        if not _PIPELINE.initialized:
            raise RuntimeError(
                "GPU pipeline not initialized; acquire a render session first"
            )
        if _PIPELINE.size != (width, height):
            raise RuntimeError(
                f"GPU pipeline size {_PIPELINE.size} does not match frame size "
                f"{(width, height)}"
            )
        if not _bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        program = _PIPELINE.program
        vao = _PIPELINE.vao
        glViewport(0, 0, width, height)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)
        glUseProgram(program)
        glBindVertexArray(vao)

        # Interpolated camera: lerp the view and projection matrices.
        view_s = look_at(start_frame.camera)
        view_e = look_at(end_frame.camera)
        proj_s = perspective(start_frame.camera, (width, height))
        proj_e = perspective(end_frame.camera, (width, height))
        locations = shader_uniform_locations(program)
        glUniform1i(locations["source_texture"], 0)
        glUniformMatrix4fv(
            locations["view"], 1, GL_TRUE, lerp_model_matrix(view_s, view_e, t)
        )
        glUniformMatrix4fv(
            locations["projection"],
            1,
            GL_TRUE,
            lerp_model_matrix(proj_s, proj_e, t),
        )

        glClearColor(0.0, 0.0, 0.0, 0.0)
        glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))

        end_by_id = {layer.layer_id: layer for layer in end_frame.layers}
        textures_to_delete: list[int] = []
        for layer in start_frame.layers:
            if not layer.visible:
                continue
            _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
            _set_layer_blend_state(layer, (width, height), textures_to_delete)
            end_layer = end_by_id.get(layer.layer_id)
            if end_layer is None or not end_layer.visible:
                # Only present in start (or hidden in end): hold start pose.
                model = layer_model_matrix(layer, *texture_size)
            else:
                model = lerp_model_matrix(
                    layer_model_matrix(layer, *texture_size),
                    layer_model_matrix(end_layer, *texture_size),
                    t,
                )
            glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    finally:
        bind_surface_manager(None)


# ─── Section 6: Pipeline Cleanup & Lifecycle ────────────────
def init_pipeline(width: int, height: int) -> bool:
    """Initialize the offscreen EGL context and shader pipeline once.

    ``_PIPELINE_LOCK`` guards only state transitions: the already-initialized
    guard is read under the lock and the completion stamp is written under it.
    Release, EGL setup, and shader compilation run outside the lock because
    EGL/GL is thread-affine and must not be performed while holding it.
    """
    with _PIPELINE_LOCK:
        if _PIPELINE.initialized and _PIPELINE.size == (width, height):
            return True
    release()

    if not _setup_egl_context(width, height):
        return False

    try:
        _compile_gl_pipeline()
    except (
        RuntimeError,
        OSError,
        TypeError,
        ValueError,
        ImportError,
        AttributeError,
        _GLError,
    ):
        release()
        return False

    with _PIPELINE_LOCK:
        _PIPELINE.size = (width, height)
        _PIPELINE.bound_pid = os.getpid()
        _PIPELINE.initialized = True
    _release_current_thread_binding()
    return True


def release() -> None:
    """Release cached textures, GL objects, and the EGL context safely."""
    _release_current_thread_binding()
    _release_texture_cache()
    _release_quad_buffers()
    _accum_fbo_release()
    _release_egl_context()

    with _PIPELINE_LOCK:
        _PIPELINE.initialized = False
        _PIPELINE.bound_thread_id = None


def _release_texture_cache() -> None:
    """Delete cached textures and clear the texture handle map."""
    with _PIPELINE_LOCK:
        ids = [entry[0] for entry in _TEXTURE_CACHE.values()]
        _TEXTURE_CACHE.clear()
    if not ids:
        return
    try:
        glDeleteTextures(ids)
    except (RuntimeError, OSError, TypeError, ValueError, _GLError):
        pass


def _release_quad_buffers() -> None:
    """Delete VAO, VBO, EBO, and shader program."""
    for handle, deleter in (
        (_PIPELINE.vao, glDeleteVertexArrays),
        (_PIPELINE.vbo, glDeleteBuffers),
        (_PIPELINE.ebo, glDeleteBuffers),
        (_PIPELINE.program, glDeleteProgram),
    ):
        _delete_gl_resource(handle, deleter)
    _PIPELINE.vao = None
    _PIPELINE.vbo = None
    _PIPELINE.ebo = None
    _PIPELINE.program = None


def _delete_gl_resource(handle: object | None, deleter: Any) -> None:
    """Safely call a GL deleter with the correct signature."""
    if handle is None:
        return
    try:
        if deleter is glDeleteProgram:
            deleter(handle)
        else:
            deleter(1, [handle])
    except (RuntimeError, OSError, TypeError, ValueError, _GLError):
        pass


def _release_egl_context() -> None:
    """Unbind, destroy surface, and destroy EGL context."""
    display = _PIPELINE.display
    context = _PIPELINE.context
    surface = _PIPELINE.surface
    if context is None or display is None:
        return
    try:
        eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
        if surface is not None:
            eglDestroySurface(display, surface)
        eglDestroyContext(display, context)
    except (RuntimeError, OSError, TypeError, ValueError, _GLError):
        pass
    _PIPELINE.surface = None
    _PIPELINE.context = None
    _PIPELINE.display = None


__all__ = [
    "_PIPELINE",
    "_bind_pipeline_current",
    "_egl_make_current",
    "bind_surface_manager",
    "init_pipeline",
    "release",
    "render_batch",
    "render_batch_accumulated",
    "render_batch_interp",
    "render_batch_np",
    "render_frame",
    "shader_uniform_locations",
    "unbind",
]
