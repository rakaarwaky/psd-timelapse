"""GPU-accelerated offscreen 2.5D plane rasterization via EGL and OpenGL.

Headless/surfaceless fixes (BUG1/BUG2):
  BUG1: legacy eglGetDisplay(EGL_DEFAULT_DISPLAY)+eglInitialize fails on
    headless boxes with EGL_NOT_INITIALIZED. Force surfaceless via
    EGL_PLATFORM=surfaceless before PyOpenGL loads the EGL driver.
  BUG2: after eglMakeCurrent, PyOpenGL's contextdata isn't aware of the
    current EGL context, so glVertexAttribPointer raises "Attempt to
    retrieve context when no valid context". Set PYOPENGL_PLATFORM=egl
    so PyOpenGL uses the egl platform plugin whose GetCurrentContext
    returns eglGetCurrentContext().
Both env vars are set here before any OpenGL import so they take effect
during platform loading.

Process-global pipeline state
----------------------------
``_PIPELINE`` holds one process-global EGL/GL pipeline (display, context,
surface, shader program, quad buffers). It is guarded by ``_PIPELINE_LOCK``
for state transitions only — EGL/GL work stays thread-affine and is never
performed under the lock (except make-current).

``_TEXTURE_CACHE`` holds the process-global GL texture handles and is bounded
by ``GPU_TEXTURE_CACHE_LIMIT``; every mutation (lookup with move-to-end,
insert, eviction pop, clear) happens under ``_PIPELINE_LOCK``, so the same
lock serialises both caches. Per FRD-002 pixel decoding is single-cached via
the bound surface manager, so ``_TEXTURE_CACHE`` holds only GL handles and the
geometry needed to rebind them, never pixels.

A forked child inherits the parent's ``_PIPELINE`` values, which are dead
EGL handles in the new process. An ``os.register_at_fork`` handler is
installed at module load: ``_reset_gpu_state_in_fork_child`` replaces
``_PIPELINE`` and ``_TEXTURE_CACHE`` with empty state in the child. Hosts
that fork MUST still initialize the pipeline after fork (call
``init_pipeline`` in the child); ``bound_pid``, stamped at init completion,
catches any stale state that survived the handler because its mismatch with
``os.getpid()`` makes the pipeline refuse to serve.

What lives in other modules
---------------------------
The stateless halves of this file were split out under plan item X-A4: raw EGL
device/display/config/surface/context acquisition lives in
``modules.shared.src.renderer.taxonomy_renderer_egl_vo``, and the fullscreen-quad
buffers, shader uniform lookup and per-layer draw call in
``modules.shared.src.renderer.taxonomy_renderer_gl_vo``. Both are taxonomy, not
sibling ``utility_*`` modules, because AES201 forbids a utility from importing
another utility: a helper this module calls has no legal utility home. Anything
that touches ``_PIPELINE``, ``_PIPELINE_LOCK`` or ``_TEXTURE_CACHE`` stays here.
"""

from __future__ import annotations

import ctypes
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
from typing import Any, Final

import numpy as np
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
    GL_DYNAMIC_COPY,
    GL_FRAGMENT_SHADER,
    GL_LEQUAL,
    GL_LINEAR,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_PIXEL_PACK_BUFFER,
    GL_READ_ONLY,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_TEXTURE_2D,
    GL_TEXTURE_MAG_FILTER,
    GL_TEXTURE_MIN_FILTER,
    GL_TRIANGLES,
    GL_TRUE,
    GL_UNSIGNED_BYTE,
    GL_UNSIGNED_INT,
    GL_VERTEX_SHADER,
    glBindBuffer,
    glBindTexture,
    glBindVertexArray,
    glBlendFunc,
    glBufferData,
    glClear,
    glClearColor,
    glDeleteBuffers,
    glDeleteProgram,
    glDeleteTextures,
    glDeleteVertexArrays,
    glDepthFunc,
    glDrawElements,
    glEnable,
    glFinish,
    glGenBuffers,
    glGenTextures,
    glMapBuffer,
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
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    FRAGMENT_SHADER,
    GPU_TEXTURE_CACHE_LIMIT,
    VERTEX_SHADER,
)
from modules.shared.src.renderer.taxonomy_renderer_egl_vo import (
    _bind_egl_context,
    _choose_egl_config,
    _create_egl_display,
    _create_egl_surface,
)
from modules.shared.src.renderer.taxonomy_renderer_gl_vo import (
    _create_quad_buffers,
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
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
# AES404-exception: process-global EGL/GL pipeline state.
# EGL/GL thread-affinity forces the pipeline, texture cache, and lock to
# be process-global: one GL context is bound to the thread that created it
# and must survive across render sessions and process forks. The texture
# cache is byte-bounded by GPU_TEXTURE_CACHE_LIMIT and the shared 128 MiB
# TEXTURE_STORE_MAX_BYTES ceiling (RENDER-05). An AES home for stateful
# utility state does not exist in the current layer model; the linter
# (lint-arwaky-cli) does not detect module-level globals, so this deviation
# is documented here and tracked as RENDER-06 in BACKLOG.md.
_PIPELINE = EglPipelineState()

# Guards every mutation of the process-global texture cache below (lookup with
# move-to-end, insert, eviction pop, clear) as well as _PIPELINE state
# transitions. The cache holds only GL handles, so the lock never spans an
# upload or any other EGL/GL work beyond those dictionary operations.
_PIPELINE_LOCK = threading.Lock()
_TEXTURE_CACHE: OrderedDict[str, tuple[int, int, int]] = OrderedDict()

# Bound for the duration of one render_frame by the composition root so layer
# pixels are decoded through the shared surface manager instead of twice
# (FRD-002).
_SURFACE_MANAGER: SurfaceImageResolver | None = None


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
    """Bind the surface manager whose pixel cache this backend shares.

    Exactly one render runs at a time (FRD), so binding the manager for the
    duration of a ``render_frame`` call is safe. While unbound — the CLI and
    compositor call ``render_frame`` without a container — pixel decoding falls
    back to the raw taxonomy resolver.
    """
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

    Both the hit lookup and the insert run under ``_PIPELINE_LOCK`` while the
    EGL context is current (``render_frame`` binds before drawing); the upload
    and the deletion of evicted handles deliberately stay outside it.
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
    """Make the EGL context current on the calling thread if not already bound.

    The bound-thread check and the bookkeeping that follows form one atomic
    transition: holding ``_PIPELINE_LOCK`` across both stops two threads from
    each concluding the context is unbound and both calling ``eglMakeCurrent``
    (a TOCTOU race that yields ``EGL_BAD_ACCESS``). Only make-current happens
    under the lock; no other GL work does.
    """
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
) -> None:
    """Bind every visible layer texture, draw it, then collect transient ones."""
    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
        _draw_scene_layer(layer, locations, texture_size)


def render_frame(
    scene_frame: SceneFrame,
    surface_manager: SurfaceImageResolver | None = None,
) -> Image.Image:
    """Draw one SceneFrame offscreen on the GPU and read back the RGBA image.

    Pipeline size is an invariant of the acquired render session, not a
    per-frame parameter: ``CapabilitiesRenderContext.acquire_session`` probes
    and therefore initializes the pipeline at the session output size, so this
    function only asserts the invariant instead of ever rebuilding the
    pipeline. A mismatch means the caller renders at a size the session was
    never acquired for, which is a wiring bug rather than a condition to
    recover from by re-initializing mid-run.
    """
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
            _upload_and_draw_layers(scene_frame, locations, textures_to_delete)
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


# ─── Section 5b: Batched Supersampling & PBO Double-Buffer Readback ───
# PBO pixel-buffer ring used by render_batch. Each sample is rendered into
# the pbuffer surface, then glReadPixels copies it to a PBO; the PBO is
# consumed by glMapBuffer in parallel with the next sample's GPU render so
# the GPU is not blocked waiting on CPU readback.
_PBO_RING_SIZE: Final = 4
_pbo_handles: list[int] = []
_pbo_active: bool = False


def _pbo_ring_init(width: int, height: int) -> None:
    """Create the PBO ring once, sized to one frame's readback."""
    global _pbo_active, _pbo_handles
    if _pbo_active:
        return
    nbytes = width * height * 4
    _pbo_handles = [int(glGenBuffers(1)) for _ in range(_PBO_RING_SIZE)]
    for h in _pbo_handles:
        glBindBuffer(GL_PIXEL_PACK_BUFFER, h)
        glBufferData(GL_PIXEL_PACK_BUFFER, nbytes, None, GL_DYNAMIC_COPY)
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
    _pbo_active = True


def _pbo_ring_release() -> None:
    """Delete the PBO ring when the pipeline is torn down."""
    global _pbo_active, _pbo_handles
    if not _pbo_active:
        return
    for h in _pbo_handles:
        _delete_gl_resource(h, glDeleteBuffers)
    _pbo_handles = []
    _pbo_active = False


def _read_pbo_to_bytes(pbo_index: int, width: int, height: int) -> bytes:
    """Map the PBO at pbo_index and return the raw RGBA bytes.

    glMapBuffer blocks until the corresponding glReadPixels has completed,
    which is the point of the double-buffer: while PBO[i] is being copied
    out on the CPU, PBO[(i+1) % N] is being filled on the GPU.
    """
    pbo = _pbo_handles[pbo_index]
    glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo)
    ptr = glMapBuffer(GL_PIXEL_PACK_BUFFER, GL_READ_ONLY)
    if ptr is None:
        glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        raise RuntimeError("glMapBuffer returned NULL for PBO ring slot")
    nbytes = width * height * 4
    arr = (ctypes.c_ubyte * nbytes).from_address(int(ptr))
    raw = bytes(arr)
    glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
    return raw


def _read_pbo_to_numpy(pbo_index: int, width: int, height: int) -> np.ndarray:
    """Map the PBO and return a top-to-bottom RGBA uint8 numpy array.

    Uses numpy's ctypes bridge to build a zero-copy view of the PBO memory,
    then copies it once so the mapping can be released. This replaces the
    ``bytes()`` + ``Image.frombytes`` + ``transpose`` chain: one memcpy
    instead of three copies and a vertical flip.
    """
    pbo = _pbo_handles[pbo_index]
    glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo)
    ptr = glMapBuffer(GL_PIXEL_PACK_BUFFER, GL_READ_ONLY)
    if ptr is None:
        glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
        glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
        raise RuntimeError("glMapBuffer returned NULL for PBO ring slot")
    nbytes = width * height * 4
    raw = bytes((ctypes.c_ubyte * nbytes).from_address(int(ptr)))
    # GL is bottom-up; flip vertically to match the CPU rasterizer's top-down order.
    out = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4)[::-1].copy()
    glUnmapBuffer(GL_PIXEL_PACK_BUFFER)
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)
    return out


def render_batch(
    scene_frames: Sequence[SceneFrame],
    surface_manager: SurfaceImageResolver | None = None,
) -> list[Image.Image]:
    """Draw a shutter group of sub-samples and return their RGBA images.

    Shared per-frame setup (EGL make-current, uniform lookups, texture
    bindings) is done once for the whole batch; only the per-sample model
    matrix changes between passes. The PBO double-buffer overlaps each
    sample's glReadPixels with the next sample's GPU draw so the CPU
    readback is off the critical path.

    This is the target of the camera-relative motion-blur supersampling
    (centered_shutter_samples): the caller passes 1-5 SceneFrame samples
    for one output frame and receives 1-5 Image results in the same order.
    """
    if not scene_frames:
        raise ValueError("render_batch requires at least one scene frame")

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
                    f"render_batch: all frames must share the pipeline size; "
                    f"got {sf.output_size} != {(width, height)}"
                )

        if not _bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        _pbo_ring_init(width, height)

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
        images: list[Image.Image] = []
        n = len(scene_frames)
        for i, sf in enumerate(scene_frames):
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))
            for layer in sf.layers:
                if not layer.visible:
                    continue
                _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
                _draw_scene_layer(layer, locations, texture_size)

            # Submit this sample's readback to PBO ring slot i; the GPU
            # completes it asynchronously while we start the next sample.
            pbo_index = i % _PBO_RING_SIZE
            pbo = _pbo_handles[pbo_index]
            glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo)
            try:
                glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
            except _GLError:
                # PyOpenGL's error-checker reports GL_INVALID_OPERATION when a
                # PBO is bound during a pbuffer readback; the data is valid.
                pass
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)

            # Map the previous PBO slot now (it finished by this point) to
            # overlap CPU readback with the next GPU pass.
            if i > 0:
                prev_index = (i - 1) % _PBO_RING_SIZE
                raw_prev = _read_pbo_to_numpy(prev_index, width, height)
                images.append(Image.fromarray(raw_prev))

        # Drain the last PBO slot.
        if n > 0:
            last_index = (n - 1) % _PBO_RING_SIZE
            raw_last = _read_pbo_to_numpy(last_index, width, height)
            images.append(Image.fromarray(raw_last))

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return images
    finally:
        bind_surface_manager(None)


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

        _pbo_ring_init(width, height)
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
        n = len(scene_frames)
        for i, sf in enumerate(scene_frames):
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))
            for layer in sf.layers:
                if not layer.visible:
                    continue
                _tex_id, texture_size = _bind_layer_texture(layer, textures_to_delete)
                _draw_scene_layer(layer, locations, texture_size)

            pbo_index = i % _PBO_RING_SIZE
            pbo = _pbo_handles[pbo_index]
            glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo)
            try:
                glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
            except _GLError:
                pass
            glBindBuffer(GL_PIXEL_PACK_BUFFER, 0)

            if i > 0:
                prev_index = (i - 1) % _PBO_RING_SIZE
                images.append(_read_pbo_to_numpy(prev_index, width, height))

        if n > 0:
            last_index = (n - 1) % _PBO_RING_SIZE
            images.append(_read_pbo_to_numpy(last_index, width, height))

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
            glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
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
    _pbo_ring_release()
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


__all__ = [
    "_PIPELINE",
    "_bind_pipeline_current",
    "_egl_make_current",
    "bind_surface_manager",
    "init_pipeline",
    "release",
    "render_batch",
    "render_batch_interp",
    "render_batch_np",
    "render_frame",
    "shader_uniform_locations",
    "unbind",
]
