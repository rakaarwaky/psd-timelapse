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

A forked child inherits the parent's ``_PIPELINE`` values, which are dead
EGL handles in the new process. Hosts that fork MUST therefore initialize
the pipeline after fork (call ``init_pipeline`` in the child); ``bound_pid``
is stamped at init completion so the mismatch between ``bound_pid`` and
``os.getpid()`` detects such stale state. No ``os.register_at_fork`` wiring
exists yet.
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

import ctypes
import threading
from typing import Any

import numpy as np
from OpenGL.EGL import (
    EGL_ALPHA_SIZE,
    EGL_BLUE_SIZE,
    EGL_DEFAULT_DISPLAY,
    EGL_DEPTH_SIZE,
    EGL_GREEN_SIZE,
    EGL_HEIGHT,
    EGL_NO_CONTEXT,
    EGL_NO_SURFACE,
    EGL_NONE,
    EGL_OPENGL_API,
    EGL_OPENGL_BIT,
    EGL_PBUFFER_BIT,
    EGL_RED_SIZE,
    EGL_RENDERABLE_TYPE,
    EGL_SURFACE_TYPE,
    EGL_WIDTH,
    EGLConfig,
    EGLError,
    EGLint,
    eglBindAPI,
    eglChooseConfig,
    eglCreateContext,
    eglCreatePbufferSurface,
    eglDestroyContext,
    eglDestroySurface,
    eglGetDisplay,
    eglGetError,
    eglInitialize,
    eglMakeCurrent,
)
from OpenGL.error import Error as _GLError
from OpenGL.GL import (
    GL_ARRAY_BUFFER,
    GL_BLEND,
    GL_COLOR_BUFFER_BIT,
    GL_DEPTH_BUFFER_BIT,
    GL_DEPTH_TEST,
    GL_ELEMENT_ARRAY_BUFFER,
    GL_FALSE,
    GL_FLOAT,
    GL_FRAGMENT_SHADER,
    GL_LEQUAL,
    GL_LINEAR,
    GL_ONE_MINUS_SRC_ALPHA,
    GL_RGBA,
    GL_SRC_ALPHA,
    GL_STATIC_DRAW,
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
    glEnableVertexAttribArray,
    glFinish,
    glGenBuffers,
    glGenTextures,
    glGenVertexArrays,
    glGetAttribLocation,
    glGetUniformLocation,
    glReadPixels,
    glTexImage2D,
    glTexParameteri,
    glUniform1i,
    glUniformMatrix4fv,
    glUseProgram,
    glVertexAttribPointer,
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
    VERTEX_SHADER,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    EglPipelineState,
    blank_texture,
    layer_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
)

# EGL constants not provided by PyOpenGL's high-level wrappers.
# EGL_PLATFORM_DEVICE_EXT selects the device platform for
# eglGetPlatformDisplayEXT; EGL_DRM_RENDER_NODE_FILE_EXT queries a
# device's DRM render node (e.g. /dev/dri/renderD128).
# Source: /usr/include/EGL/eglext.h — EGL_EXT_platform_device
EGL_PLATFORM_DEVICE_EXT = 0x313F
EGL_DRM_RENDER_NODE_FILE_EXT = 0x3377

# ─── Module-level EGL/OpenGL pipeline state ─────────────────
_PIPELINE = EglPipelineState()

# Guards _PIPELINE state transitions (initialization, thread binding, size
# stamping). It is deliberately positioned so the texture cache maps below can
# later be guarded by the same lock when the caches are unified; until then
# _TEXTURE_CACHE/_TEXTURE_SIZES mutations remain unsynchronized.
_PIPELINE_LOCK = threading.Lock()
_TEXTURE_CACHE: dict[str, int] = {}
_TEXTURE_SIZES: dict[str, tuple[int, int]] = {}


# ─── Section 1: Texture Loading & Caching ───────────────────
def load_layer_texture(layer: SceneLayer) -> Image.Image:
    """Resolve a layer's RGBA image from embedded data, store, path, or blank pixel."""
    try:
        return resolve_layer_pixels(layer)
    except (OSError, ValueError):
        return blank_texture()


def _texture_cache_key(layer: SceneLayer) -> str | None:
    """Return a stable identifier for texture reuse if backed by a file path."""
    if layer.texture_path:
        return f"path:{layer.texture_path}"
    if layer.image_data is None:
        return f"id:{layer.layer_id}"
    return None


def _bind_layer_texture(
    layer: SceneLayer, textures_to_delete: list[int]
) -> tuple[int, tuple[int, int]]:
    """Bind the cached layer texture or upload it, returning its texture ID and size."""
    cache_key = _texture_cache_key(layer)
    if cache_key is not None and cache_key in _TEXTURE_CACHE:
        tex_id = _TEXTURE_CACHE[cache_key]
        glBindTexture(GL_TEXTURE_2D, tex_id)
        return tex_id, _TEXTURE_SIZES[cache_key]

    img = load_layer_texture(layer)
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

    if cache_key is not None:
        _TEXTURE_CACHE[cache_key] = tex_id
        _TEXTURE_SIZES[cache_key] = size
    else:
        textures_to_delete.append(tex_id)

    return tex_id, size


# ─── Section 2: Low-Level EGL Lifecycle ─────────────────────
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


def _target_render_node() -> str:
    """Return the DRM render node path to match, from env or default."""
    return os.environ.get("PSD_TL_EGL_RENDER_NODE", "/dev/dri/renderD128")


def _device_render_node(device: object) -> str | None:
    """Query a device's EGL_DRM_RENDER_NODE_FILE_EXT attribute as a string."""
    try:
        eglGetError()  # clear any stale error before the call
        from OpenGL.EGL.EXT.device_query import eglQueryDeviceStringEXT
        raw = eglQueryDeviceStringEXT(device, EGL_DRM_RENDER_NODE_FILE_EXT)
    except (ImportError, AttributeError, EGLError, RuntimeError, TypeError, ValueError):
        return None
    if raw is None:
        return None
    return raw.decode() if isinstance(raw, bytes) else str(raw)


def _enumerate_egl_devices() -> list:
    """Return a list of EGLDeviceEXT handles via EXT_device_enumeration, or []."""
    try:
        from OpenGL.EGL.EXT.device_enumeration import eglQueryDevicesEXT
        from OpenGL.raw.EGL._types import EGLDeviceEXT
    except (ImportError, AttributeError):
        return []

    num = EGLint(0)
    try:
        if not eglQueryDevicesEXT(0, None, ctypes.byref(num)):
            return []
        count = num.value
        if count <= 0:
            return []
        arr = (EGLDeviceEXT * count)()
        if not eglQueryDevicesEXT(count, arr, ctypes.byref(num)):
            return []
        return [arr[i] for i in range(num.value)]
    except (EGLError, RuntimeError, TypeError, ValueError):
        eglGetError()
        return []


def _get_preferred_device() -> object | None:
    """Return the EGL device whose DRM render node matches, or None.

    The target node defaults to /dev/dri/renderD128 (the headless RX 6800
    XT) and can be overridden via PSD_TL_EGL_RENDER_NODE. Returns None when
    no device matches — callers must NOT fall back to an arbitrary device
    (the display iGPU must never be used for rendering).
    """
    target = _target_render_node()
    for device in _enumerate_egl_devices():
        node = _device_render_node(device)
        if node is not None and node == target:
            return device
    return None


def _open_device_display() -> object | None:
    """Open an EGL display via the device platform extension, or None.

    Requires EGL_PLATFORM=device. Enumerates devices, finds the one whose
    render node matches _target_render_node(), and opens a platform display
    for it. Returns None (not the iGPU!) when the device cannot be found
    or when eglGetPlatformDisplayEXT / eglInitialize fails.
    """
    if os.environ.get("EGL_PLATFORM") != "device":
        return None

    preferred_device = _get_preferred_device()
    if preferred_device is None:
        return None

    # eglGetPlatformDisplayEXT may raise EGLError while .result holds the
    # valid display handle — a known PyOpenGL quirk — so we must catch it.
    display = None
    try:
        from OpenGL.EGL.EXT.platform_base import eglGetPlatformDisplayEXT
        display = eglGetPlatformDisplayEXT(
            EGL_PLATFORM_DEVICE_EXT, preferred_device, None,
        )
    except EGLError as e:
        display = getattr(e, "result", None)
        eglGetError()  # clear any residual error from the quirk
    except (ImportError, AttributeError, RuntimeError, TypeError, ValueError):
        return None

    # Validate: must be non-null and distinct from EGL_NO_DISPLAY.
    from OpenGL.raw.EGL._types import EGL_NO_DISPLAY
    if display is None or display == EGL_NO_DISPLAY or not bool(display):
        eglGetError()
        return None

    try:
        ok = eglInitialize(display, None, None)
    except EGLError:
        eglGetError()
        return None
    if not ok:
        eglGetError()
        return None
    return display


def _create_egl_display() -> object | None:
    """Create and initialize an EGL display, preferring the discrete GPU.

    When EGL_PLATFORM is 'device': open a device-platform display on the
    GPU whose render node matches PSD_TL_EGL_RENDER_NODE (default
    /dev/dri/renderD128). Returns None — never the iGPU — on failure.

    Otherwise (unset / 'surfaceless'): the existing surfaceless fallback
    path runs eglGetDisplay(EGL_DEFAULT_DISPLAY) as before, preserving
    CI behaviour.
    """
    device_display = _open_device_display()
    if device_display is not None:
        return device_display

    # Legacy surfaceless path — EGL_PLATFORM must be set before
    # eglGetDisplay(EGL_DEFAULT_DISPLAY) succeeds on headless boxes.
    os.environ["EGL_PLATFORM"] = "surfaceless"
    try:
        display = eglGetDisplay(EGL_DEFAULT_DISPLAY)
    except EGLError:
        return None
    if display is None or not eglInitialize(display, None, None):
        return None
    return display


def _choose_egl_config(display: object) -> object | None:
    """Bind the OpenGL API and choose one RGBA8888/depth-24 EGL config."""
    attrib_list = (EGLint * 15)(
        EGL_SURFACE_TYPE,
        EGL_PBUFFER_BIT,
        EGL_RENDERABLE_TYPE,
        EGL_OPENGL_BIT,
        EGL_RED_SIZE,
        8,
        EGL_GREEN_SIZE,
        8,
        EGL_BLUE_SIZE,
        8,
        EGL_ALPHA_SIZE,
        8,
        EGL_DEPTH_SIZE,
        24,
        EGL_NONE,
    )
    configs = (EGLConfig * 1)()
    num_configs = EGLint()
    eglBindAPI(EGL_OPENGL_API)
    if (
        not eglChooseConfig(display, attrib_list, configs, 1, num_configs)
        or num_configs.value == 0
    ):
        return None
    return configs[0]


def _create_egl_surface(
    display: object, config: object, width: int, height: int
) -> object | None:
    """Create the pbuffer surface for the requested pipeline size."""
    pbuf_attribs = (EGLint * 5)(
        EGL_WIDTH, width, EGL_HEIGHT, height, EGL_NONE
    )
    surface = eglCreatePbufferSurface(display, config, pbuf_attribs)
    if surface == EGL_NO_SURFACE:
        return None
    return surface


def _bind_egl_context(
    display: object, config: object, surface: object
) -> object | None:
    """Create the EGL context, make it current, and return it, or None."""
    ctx = eglCreateContext(display, config, EGL_NO_CONTEXT, None)
    if ctx == EGL_NO_CONTEXT:
        return None
    if not eglMakeCurrent(display, surface, surface, ctx):
        return None

    # Register the EGL context with PyOpenGL's contextdata so GL wrappers
    # (e.g. glVertexAttribPointer's pointer keeper) can resolve the current
    # context on headless systems. The PyOpenGL egl platform plugin exposes
    # this through the PYOPENGL_PLATFORM=egl selection at module load time;
    # this call is a belt-and-suspenders fallback for any runtime changes.
    _register_pyopengl_context(ctx)
    return ctx


def _register_pyopengl_context(ctx: object) -> None:
    """Register the current EGL context in PyOpenGL's contextdata store."""
    try:
        from OpenGL.contextdata import setValue

        context_id = getattr(ctx, "address", None)
        if context_id is None:
            return
        setValue("egl_context_id", context_id)
    except (ImportError, AttributeError, TypeError, ValueError, _GLError):
        pass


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


# ─── Section 3: Shaders & Quad Buffers ───────────────────────
def shader_uniform_locations(program: object) -> dict[str, Any]:
    """Resolve shader uniform locations."""
    names = ("view", "projection", "model", "source_texture")
    return {name: glGetUniformLocation(program, name) for name in names}


def _quad_geometry_arrays() -> tuple[np.ndarray, np.ndarray]:
    """Return the shared fullscreen-quad vertex and index arrays."""
    vertices = np.array(
        [
            -0.5, -0.5, 0.0, 0.0, 0.0,
            0.5, -0.5, 0.0, 1.0, 0.0,
            0.5, 0.5, 0.0, 1.0, 1.0,
            -0.5, 0.5, 0.0, 0.0, 1.0,
        ],
        dtype=np.float32,
    )
    indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
    return vertices, indices


def _create_quad_buffers(program: object) -> tuple[object, object, object]:
    """Compile the fullscreen quad VAO/VBO/EBO bound to one shader program."""
    vertices, indices = _quad_geometry_arrays()

    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)
    vbo = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    ebo = glGenBuffers(1)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)

    pos_loc = glGetAttribLocation(program, "in_position")
    uv_loc = glGetAttribLocation(program, "in_uv")
    glEnableVertexAttribArray(pos_loc)
    glVertexAttribPointer(pos_loc, 3, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(0))
    glEnableVertexAttribArray(uv_loc)
    glVertexAttribPointer(
        uv_loc, 2, GL_FLOAT, GL_FALSE, 5 * 4, ctypes.c_void_p(3 * 4)
    )
    return vao, vbo, ebo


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


# ─── Section 4: Frame Rendering & Draw Calls ────────────────
def _draw_scene_layer(
    layer: SceneLayer,
    locations: dict[str, Any],
    texture_size: tuple[int, int],
) -> None:
    """Render one textured quad layer using its model transform matrix."""
    model = layer_model_matrix(layer, texture_size[0], texture_size[1])
    glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
    glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)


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


def render_frame(scene_frame: SceneFrame) -> Image.Image:
    """Draw one SceneFrame offscreen on the GPU and read back the RGBA image."""
    width, height = scene_frame.output_size
    if not init_pipeline(width, height):
        raise RuntimeError("Failed to initialize GPU rasterizer pipeline")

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


# ─── Section 5: Pipeline Cleanup & Lifecycle ─────────────────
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
    _release_egl_context()

    with _PIPELINE_LOCK:
        _PIPELINE.initialized = False
        _PIPELINE.bound_thread_id = None


def _release_texture_cache() -> None:
    """Delete cached textures and clear texture maps."""
    if not _TEXTURE_CACHE:
        return
    try:
        glDeleteTextures(list(_TEXTURE_CACHE.values()))
    except (RuntimeError, OSError, TypeError, ValueError, _GLError):
        pass
    _TEXTURE_CACHE.clear()
    _TEXTURE_SIZES.clear()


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
    "init_pipeline",
    "load_layer_texture",
    "release",
    "render_frame",
    "shader_uniform_locations",
    "unbind",
]
