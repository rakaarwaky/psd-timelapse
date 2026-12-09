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
from typing import Any

import numpy as np
import numpy.ctypeslib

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
        GL_ARRAY_BUFFER,
        GL_BLEND,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_DYNAMIC_COPY,
        GL_FRAGMENT_SHADER,
        GL_FRAMEBUFFER,
        GL_LEQUAL,
        GL_LINEAR,
        GL_MAP_READ_BIT,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_PIXEL_PACK_BUFFER,
        GL_RGBA,
        GL_SRC_ALPHA,
        GL_TEXTURE0,
        GL_TEXTURE_2D,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_TRIANGLES,
        GL_TRUE,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
        GL_VERTEX_SHADER,
        glActiveTexture,
        glBindBuffer,
        glBindFramebuffer,
        glBindTexture,
        glBindVertexArray,
        glBlendFunc,
        glBufferData,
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
        glGenBuffers,
        glGenTextures,
        glMapBufferRange,
        glReadPixels,
        glTexImage2D,
        glTexParameteri,
        glUniform1i,
        glUniformMatrix4fv,
        glUnmapBuffer,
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
    GL_ARRAY_BUFFER = GL_BLEND = GL_COLOR_BUFFER_BIT = GL_DEPTH_BUFFER_BIT = None
    GL_DEPTH_TEST = None
    GL_DYNAMIC_COPY = GL_FRAGMENT_SHADER = GL_FRAMEBUFFER = GL_LEQUAL = None
    GL_LINEAR = GL_MAP_READ_BIT = None
    GL_ONE_MINUS_SRC_ALPHA = None
    GL_PIXEL_PACK_BUFFER = None
    GL_RGBA = GL_SRC_ALPHA = None
    GL_TEXTURE_2D = None
    GL_TEXTURE_MAG_FILTER = None
    GL_TEXTURE_MIN_FILTER = None
    GL_TEXTURE0 = None
    GL_TRIANGLES = GL_TRUE = GL_UNSIGNED_BYTE = None
    GL_UNSIGNED_INT = GL_VERTEX_SHADER = None
    glActiveTexture = None
    glBindBuffer = glBindFramebuffer = glBindTexture = glBindVertexArray = None
    glBlendFunc = glClear = glClearColor = None
    glBufferData = None
    glDeleteBuffers = glDeleteFramebuffers = glDeleteProgram = None
    glDeleteTextures = glDeleteVertexArrays = None
    glDepthFunc = glDrawElements = glEnable = None
    glFinish = glGenBuffers = glGenTextures = None
    glMapBufferRange = None
    glReadPixels = None
    glTexImage2D = glTexParameteri = glUniform1i = None
    glUniformMatrix4fv = None
    glUnmapBuffer = None
    glUseProgram = glViewport = None
    shaders = None
from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_blend_vo import (
    _CPU_FALLBACK_MODES,
    _set_layer_blend_state,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    FRAGMENT_SHADER,
    GPU_TEXTURE_CACHE_LIMIT,
    VERTEX_SHADER,
)
from modules.renderer.src.taxonomy_renderer_egl_vo import (
    _bind_egl_context,
    _choose_egl_config,
    _create_egl_display,
    _create_egl_surface,
)
from modules.renderer.src.taxonomy_renderer_fbo_vo import (
    COLOR_BURN_FRAGMENT_SHADER,
    OVERLAY_FRAGMENT_SHADER,
    blit_fbo,
    compile_blend_shader,
    create_blend_fbo,
    delete_blend_fbo,
    run_blend_shader_pass,
)
from modules.renderer.src.taxonomy_renderer_gl_vo import (
    _create_quad_buffers,
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.renderer.src.taxonomy_renderer_vo import (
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

# ─── Module-level EGL/OpenGL pipeline state ─────────────────
# AES404-exception (RENDER-06): process-global EGL/GL state.
_PIPELINE = EglPipelineState()
_PIPELINE_LOCK = threading.Lock()
_TEXTURE_CACHE: OrderedDict[str, tuple[int, int, int]] = OrderedDict()
_SURFACE_MANAGER: SurfaceImageResolver | None = None

# ─── PBO readback ring ──────────────────────────────────────
# Triple-buffered pixel-pack PBO ring.  Each buffer is sized to one full
# frame (width * height * 4 bytes).  ``read_frame`` maps the next ring slot,
# issues ``glReadPixels`` into it (asynchronous DMA, no ``glFinish``), and
# maps the slot two steps back to copy the previous frame's data out while
# the GPU is still writing the current one.  When the PBO path returns
# all-zero (the known EGL driver bug that motivated the original removal),
# the ring self-disables and the caller falls back to a direct
# ``glReadPixels`` into a Python bytes buffer.
_PBO_RING: list[dict[str, object]] = []
_PBO_INDEX = 0
_PBO_DISABLED = False


def _pbo_ring_available() -> bool:
    """Return True when the PBO ring is enabled and initialised."""
    if _PBO_DISABLED:
        return False
    if glMapBufferRange is None or glBindBuffer is None:
        return False
    return bool(_PBO_RING)


def _init_pbo_ring(width: int, height: int) -> None:
    """Allocate the triple-buffer PBO ring for one (width, height) pipeline."""
    global _PBO_RING, _PBO_INDEX
    _pbo_ring_release()
    byte_count = width * height * 4
    buffers = []
    for _ in range(3):
        buf = glGenBuffers(1)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, buf)
        glBufferData(GL_PIXEL_PACK_BUFFER, byte_count, None, GL_DYNAMIC_COPY)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        buffers.append({"id": int(buf), "bytes": byte_count})
    _PBO_RING = buffers
    _PBO_INDEX = 0


def _pbo_ring_release() -> None:
    """Destroy every PBO in the ring and reset the state flags."""
    global _PBO_RING, _PBO_DISABLED
    for entry in _PBO_RING:
        try:
            glDeleteBuffers(1, [entry["id"]])
        except (RuntimeError, OSError, TypeError, ValueError, _GLError):
            pass
    _PBO_RING = []
    _PBO_DISABLED = False


def _pbo_read_frame(width: int, height: int) -> np.ndarray | None:
    """Read the current default framebuffer through the PBO ring.

    Returns a top-to-bottom RGBA uint8 numpy array on success, or ``None``
    when the PBO path is unavailable, disabled, or returned all-zero (the
    caller then falls back to the direct ``glReadPixels`` path).

    Triple-buffer pattern:
      * slot ``i``   — the slot the GPU is *writing* right now
      * slot ``i-1`` — the previous frame, now fully resident; map and copy
      * slot ``i-2`` — two frames back, already consumed by the caller

    ``glMapBufferRange(GL_MAP_READ_BIT)`` performs an asynchronous DMA
    without a ``glFinish`` stall, and the data is valid until
    ``glUnmapBuffer``.  When the driver returns null or the mapped region
    is all-zero (the known EGL bug), the ring self-disables and the caller
    takes the fallback path.

    GL state is restored to a clean state (PBO unbound, default FBO bound)
    before any ``None`` return so the caller's fallback ``glReadPixels``
    is safe.
    """
    global _PBO_INDEX, _PBO_DISABLED
    if not _pbo_ring_available():
        return None
    if _PBO_INDEX >= len(_PBO_RING):
        _init_pbo_ring(width, height)
        if not _pbo_ring_available():
            return None
    write_slot = _PBO_RING[_PBO_INDEX % 3]
    read_slot = _PBO_RING[(_PBO_INDEX - 1) % 3]
    # Issue the DMA write into the current slot (async).
    try:
        glBindBuffer(GL_PIXEL_PACK_BUFFER, write_slot["id"])
        glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
    except _GLError:
        # The PBO is not compatible with the current FBO (size mismatch
        # after a re-init, or a driver quirk).  Drop to the fallback path.
        _PBO_DISABLED = True
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        return None
    _PBO_INDEX += 1
    # Map the previous slot to copy the fully-resident frame out.
    glBindBuffer(GL_PIXEL_PACK_BUFFER, read_slot["id"])
    ptr = glMapBufferRange(GL_PIXEL_PACK_BUFFER, 0, read_slot["bytes"], GL_MAP_READ_BIT)
    if not ptr:
        # Driver returned null (all-zero PBO bug): disable and restore
        # clean GL state so the caller's glReadPixels fallback is safe.
        _PBO_DISABLED = True
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        return None
    try:
        arr = np.ctypeslib.as_array(ptr, shape=(height, width, 4))
    finally:
        glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
    # The PBO maps bottom-up; flip to top-to-bottom.
    flipped = arr[::-1].copy()
    # Detect the all-zero driver bug: a legitimate render always has at
    # least one non-zero pixel (the background plane covers the full
    # canvas).  When the PBO returns all-zero, disable the ring so the
    # caller's glReadPixels fallback produces correct output.
    if not flipped.any():
        _PBO_DISABLED = True
        return None
    return flipped.astype(np.uint8)

# ─── GPU-native blend FBO state (overlay / color_burn) ─────
# Lazily initialised on the first FX layer; destroyed by release().
_BLEND_FBO: dict[str, Any] = {}


def _ensure_blend_fbo(width: int, height: int) -> None:
    """Lazy-init the blend FBO pair + shader programs for the default-FB path."""
    if _BLEND_FBO.get("fbo"):
        return
    _BLEND_FBO["fbo"], _BLEND_FBO["tex"] = create_blend_fbo(width, height)
    _BLEND_FBO["overlay_prog"] = compile_blend_shader(OVERLAY_FRAGMENT_SHADER)
    _BLEND_FBO["color_burn_prog"] = compile_blend_shader(COLOR_BURN_FRAGMENT_SHADER)


def _release_blend_fbo() -> None:
    """Destroy the blend FBO pair + shader programs."""
    if not _BLEND_FBO.get("fbo"):
        return
    delete_blend_fbo(_BLEND_FBO["fbo"], _BLEND_FBO["tex"])
    for key in ("overlay_prog", "color_burn_prog"):
        prog = _BLEND_FBO.get(key)
        if prog:
            _delete_gl_resource(prog, glDeleteProgram)
    _BLEND_FBO.clear()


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
    """Bind the cached layer texture or upload it, returning its texture ID and size.

    Textures larger than 2× the pipeline FBO are downsampled before upload
    to cut the PCIe transfer and GPU memory footprint.  The returned size
    is the *original* layer pixel dimensions so the model matrix keeps the
    correct world-space extent; the GPU's GL_LINEAR filter interpolates the
    smaller texture to the projected layer size.
    """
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
    original_w, original_h = img.width, img.height

    # Downsample oversized textures to 2× the pipeline FBO size.  A 6100×6100
    # layer on a 1080×1920 FBO is 37 Mpx (147 MB) but the GPU only samples
    # ~2 Mpx of it; the extra 18× is pure PCIe and VRAM waste.
    # Guard: skip when the pipeline is not yet initialized (unit tests, or
    # the BLANK_TEXTURE placeholder path) so the 1×1 blank stays 1×1.
    if _PIPELINE.initialized:
        pipeline_w, pipeline_h = _PIPELINE.size
        if img.width > pipeline_w * 2 or img.height > pipeline_h * 2:
            scale = min(pipeline_w * 2 / img.width, pipeline_h * 2 / img.height, 1.0)
            new_w = max(1, round(img.width * scale))
            new_h = max(1, round(img.height * scale))
            img = img.resize((new_w, new_h), Image.LANCZOS)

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
    # Return the ORIGINAL dimensions so the model matrix projects the layer
    # at its true world-space size; the GPU bilinearly filters the smaller
    # texture up to that size.
    size = (original_w, original_h)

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
    view = look_at(scene_frame.camera)
    projection = perspective(scene_frame.camera, (width, height))
    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)

        if layer.blend_mode in _CPU_FALLBACK_MODES:
            # GPU-native blend pass for overlay / color_burn
            _ensure_blend_fbo(width, height)
            blit_fbo(0, _BLEND_FBO["fbo"], width, height)
            blend_prog = (
                _BLEND_FBO["overlay_prog"]
                if layer.blend_mode == "overlay"
                else _BLEND_FBO["color_burn_prog"]
            )
            model = layer_model_matrix(layer, texture_size[0], texture_size[1])
            run_blend_shader_pass(
                blend_prog,
                _PIPELINE.vao,
                _BLEND_FBO["tex"],
                _tex_id,
                0,
                model,
                view,
                projection,
                (width, height),
                width,
                height,
            )
            # Restore main pipeline state
            glUseProgram(_PIPELINE.program)
            glBindVertexArray(_PIPELINE.vao)
            glActiveTexture(GL_TEXTURE0)
            glUniform1i(locations["source_texture"], 0)
            glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
            glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glEnable(GL_DEPTH_TEST)
            glDepthFunc(GL_LEQUAL)
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            glViewport(0, 0, width, height)
            continue
        _set_layer_blend_state(
            layer,
            (width, height),
            textures_to_delete,
            fbo_id=0,
            scene_frame=scene_frame,
            resolve_fn=_resolve_pixels,
        )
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
        image_array = _read_frame_to_numpy(width, height)
        image = Image.fromarray(image_array)
        return image
    finally:
        bind_surface_manager(None)


# ─── Section 5c: GPU FBO Motion-Blur Accumulation (RENDER-13 option 1) ───
# Phase 1: each sample → uint8 FBO, gamma-decoded into float32 ping-pong
# accumulator with normalized shutter weight. Phase 2: resolve shader
# gamma-encodes back to sRGB. One glReadPixels replaces N CPU readbacks.
# The FBO state and per-frame draw loop live in ``utility_gpu_fbo_accum``;
# the rasterizer owns the ``FboAccumState`` instance and delegates.
from modules.renderer.src.taxonomy_renderer_fbo_accum_vo import (
    FboAccumState,
    accum_fbo_release,
)
from modules.renderer.src.taxonomy_renderer_fbo_accum_vo import (
    render_batch_accumulated as _fbo_render_batch_accumulated,
)

_FBO_STATE = FboAccumState()


def _read_frame_to_numpy(width: int, height: int) -> np.ndarray:
    """Read the current default framebuffer into a top-to-bottom numpy array.

    Uses the PBO ring first; when it is unavailable, disabled, or returned
    all-zero, falls back to a direct ``glReadPixels`` into a Python bytes
    buffer.  Either path returns a top-to-bottom ``uint8`` array.
    """
    pbo_result = _pbo_read_frame(width, height)
    if pbo_result is not None:
        return pbo_result
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    return np.frombuffer(pixels, dtype=np.uint8).reshape(height, width, 4)[::-1].copy()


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
    """Draw N shutter samples and accumulate them in a single GPU FBO pass.

    Delegates to ``utility_gpu_fbo_accum.render_batch_accumulated`` with the
    rasterizer's pipeline, texture-binding, and pixel-resolution helpers
    injected.
    """
    if not _bind_pipeline_current():
        raise RuntimeError("Failed to bind EGL context to render thread")
    return _fbo_render_batch_accumulated(
        _FBO_STATE,
        scene_frames,
        weights,
        surface_manager,
        _PIPELINE,
        _bind_layer_texture,
        bind_surface_manager,
        _resolve_pixels,
    )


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
        for sf in scene_frames:
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))
            for layer in sf.layers:
                if not layer.visible:
                    continue
                _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)

                if layer.blend_mode in _CPU_FALLBACK_MODES:
                    # GPU-native blend pass for overlay / color_burn
                    _ensure_blend_fbo(width, height)
                    blit_fbo(0, _BLEND_FBO["fbo"], width, height)
                    blend_prog = (
                        _BLEND_FBO["overlay_prog"]
                        if layer.blend_mode == "overlay"
                        else _BLEND_FBO["color_burn_prog"]
                    )
                    model = layer_model_matrix(layer, texture_size[0], texture_size[1])
                    run_blend_shader_pass(
                        blend_prog,
                        _PIPELINE.vao,
                        _BLEND_FBO["tex"],
                        _tex_id,
                        0,
                        model,
                        view,
                        projection,
                        (width, height),
                        width,
                        height,
                    )
                    # Restore main pipeline state
                    glUseProgram(program)
                    glBindVertexArray(vao)
                    glActiveTexture(GL_TEXTURE0)
                    glUniform1i(locations["source_texture"], 0)
                    glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
                    glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)
                    glEnable(GL_BLEND)
                    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
                    glEnable(GL_DEPTH_TEST)
                    glDepthFunc(GL_LEQUAL)
                    glBindFramebuffer(GL_FRAMEBUFFER, 0)
                    glViewport(0, 0, width, height)
                    continue
                _set_layer_blend_state(
                    layer,
                    (width, height),
                    textures_to_delete,
                    fbo_id=0,
                    scene_frame=sf,
                    resolve_fn=_resolve_pixels,
                )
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

            if layer.blend_mode in _CPU_FALLBACK_MODES:
                # GPU-native blend pass: blend the interpolated layer over the
                # current framebuffer in a shader, never reading pixels to CPU.
                _ensure_blend_fbo(width, height)
                blit_fbo(0, _BLEND_FBO["fbo"], width, height)
                blend_prog = (
                    _BLEND_FBO["overlay_prog"]
                    if layer.blend_mode == "overlay"
                    else _BLEND_FBO["color_burn_prog"]
                )
                run_blend_shader_pass(
                    blend_prog,
                    _PIPELINE.vao,
                    _BLEND_FBO["tex"],
                    _tex_id,
                    0,
                    model,
                    lerp_model_matrix(view_s, view_e, t),
                    lerp_model_matrix(proj_s, proj_e, t),
                    (width, height),
                    width,
                    height,
                )
                # Restore main pipeline state for the next layer.
                glUseProgram(program)
                glBindVertexArray(vao)
                glActiveTexture(GL_TEXTURE0)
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
                glEnable(GL_BLEND)
                glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
                glEnable(GL_DEPTH_TEST)
                glDepthFunc(GL_LEQUAL)
                glBindFramebuffer(GL_FRAMEBUFFER, 0)
                glViewport(0, 0, width, height)
                continue

            _set_layer_blend_state(
                layer,
                (width, height),
                textures_to_delete,
                fbo_id=0,
                scene_frame=start_frame,
                resolve_fn=_resolve_pixels,
            )
            glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
            glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

        glFinish()
        image_array = _read_frame_to_numpy(width, height)
        image = Image.fromarray(image_array)

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return image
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
        already_at_size = _PIPELINE.initialized and _PIPELINE.size == (width, height)
    if already_at_size:
        # The EGL context and shader pipeline are already built; only the
        # PBO ring may be stale (a previous release() or size change
        # dropped it).  Re-allocate it for the current size so the
        # readback path is ready.
        _init_pbo_ring(width, height)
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
    # Allocate the PBO ring for this pipeline size so the readback path is
    # ready before the first frame is rasterized.  If GL symbols are
    # unavailable the ring stays empty and the fallback path is used.
    _init_pbo_ring(width, height)
    _release_current_thread_binding()
    return True


def release() -> None:
    """Release cached textures, GL objects, and the EGL context safely."""
    _release_current_thread_binding()
    _release_texture_cache()
    _release_quad_buffers()
    _release_blend_fbo()
    _pbo_ring_release()
    accum_fbo_release(_FBO_STATE)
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
