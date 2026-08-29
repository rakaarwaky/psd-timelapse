"""GPU-accelerated offscreen 2.5D plane rasterization via EGL and OpenGL."""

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
    glUniform4f,
    glUniformMatrix4fv,
    glUseProgram,
    glVertexAttribPointer,
    glViewport,
    shaders,
)
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    FRAGMENT_SHADER,
    VERTEX_SHADER,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    look_at,
    perspective,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    blank_texture,
    layer_model_matrix,
    resolve_layer_pixels,
)


def load_layer_texture(layer: SceneLayer) -> Image.Image:
    """Resolve a layer's RGBA image from embedded data, store, path, or blank pixel."""
    try:
        return resolve_layer_pixels(layer)
    except (OSError, ValueError):
        return blank_texture()


def release_gl_resource(resource: object | None) -> None:
    """Safely release ModernGL OpenGL resources."""
    releaser = getattr(resource, "release", None)
    if callable(releaser):
        try:
            releaser()
        except (AttributeError, RuntimeError):
            pass


def shader_uniform_locations(program: object) -> dict[str, Any]:
    """Resolve every shader uniform location used by the compositor pipeline."""

    names = (
        "view",
        "projection",
        "model",
        "clip_enabled",
        "clip_bounds",
        "source_texture",
    )
    return {name: glGetUniformLocation(program, name) for name in names}


def render_scene_moderngl(
    scene_frame: SceneFrame, moderngl: Any
) -> Image.Image:
    """Render scene frame using standalone ModernGL context."""
    to_cleanup: list[object] = []
    try:
        context = moderngl.create_standalone_context(require=330)
        color = context.texture(
            (scene_frame.output_size[0], scene_frame.output_size[1]), 4
        )
        depth = context.depth_renderbuffer(scene_frame.output_size)
        framebuffer = context.framebuffer(
            color_attachments=[color], depth_attachment=depth
        )
        to_cleanup.extend([framebuffer, depth, color, context])
        framebuffer.use()
        context.viewport = (
            0, 0, scene_frame.output_size[0], scene_frame.output_size[1]
        )
        context.enable(moderngl.BLEND | moderngl.DEPTH_TEST)
        context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        framebuffer.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        program = context.program(
            vertex_shader=VERTEX_SHADER,
            fragment_shader=FRAGMENT_SHADER,
        )
        vertex_array, vertex_buffer, index_buffer = _build_quad_geometry(
            context, program
        )
        to_cleanup.extend([vertex_array, vertex_buffer, index_buffer, program])
        program["view"].write(look_at(scene_frame.camera).T.tobytes())
        program["projection"].write(
            perspective(scene_frame.camera, scene_frame.output_size).T.tobytes()
        )
        if scene_frame.clip_bounds is not None:
            program["clip_bounds"].value = scene_frame.clip_bounds

        _render_moderngl_layers(
            moderngl, context, program, vertex_array, scene_frame, to_cleanup
        )

        pixels = framebuffer.read(components=4, alignment=1)
        image = Image.frombytes("RGBA", scene_frame.output_size, pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    finally:
        for res in to_cleanup:
            release_gl_resource(res)


# ─── Module-level EGL/OpenGL pipeline state ─────────────────
_PIPELINE: dict[str, object] = {
    "display": None,
    "context": None,
    "surface": None,
    "program": None,
    "vao": None,
    "vbo": None,
    "ebo": None,
    "size": (0, 0),
    "initialized": False,
    "bound_thread_id": None,
}
_TEXTURE_CACHE: dict[str, int] = {}
_TEXTURE_SIZES: dict[str, tuple[int, int]] = {}


def _egl_make_current(display: object, surface: object, ctx: object) -> bool:
    """Safely call eglMakeCurrent, catching EGLError / _GLError / Exception."""
    try:
        res = eglMakeCurrent(display, surface, surface, ctx)
        return bool(res)
    except (_GLError, EGLError, OSError, RuntimeError, TypeError, ValueError):
        return False


def _release_current_thread_binding() -> None:
    """Unbind EGL context from the current thread."""
    display = _PIPELINE.get("display")
    if display is not None:
        _egl_make_current(display, EGL_NO_SURFACE, EGL_NO_CONTEXT)
    _PIPELINE["bound_thread_id"] = None


def unbind() -> None:
    """Exported helper to unbind the active context from the current thread."""
    _release_current_thread_binding()


def _bind_pipeline_current() -> bool:
    """Make the EGL context current on the calling thread if not already bound."""
    current_tid = threading.get_ident()
    if _PIPELINE.get("bound_thread_id") == current_tid:
        return True

    display = _PIPELINE.get("display")
    surface = _PIPELINE.get("surface")
    context = _PIPELINE.get("context")

    if display is None or surface is None or context is None:
        return False

    if not _egl_make_current(display, surface, context):
        return False

    _PIPELINE["bound_thread_id"] = current_tid
    return True


def init_pipeline(width: int, height: int) -> bool:
    """Initialize the offscreen EGL context and shader pipeline once."""
    if _PIPELINE["initialized"] and _PIPELINE["size"] == (width, height):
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

    _PIPELINE["size"] = (width, height)
    _PIPELINE["initialized"] = True
    _release_current_thread_binding()
    return True


def _create_egl_display() -> object | None:
    """Create and initialize the default EGL display, or None on failure."""
    display = eglGetDisplay(EGL_DEFAULT_DISPLAY)
    if not eglInitialize(display, None, None):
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
    return ctx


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

    _PIPELINE["display"] = display
    _PIPELINE["context"] = ctx
    _PIPELINE["surface"] = surface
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


def _compile_gl_pipeline() -> None:
    """Compile the shader program and quad buffers into _PIPELINE."""
    program = shaders.compileProgram(
        shaders.compileShader(VERTEX_SHADER, GL_VERTEX_SHADER),
        shaders.compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
    )
    vao, vbo, ebo = _create_quad_buffers(program)

    _PIPELINE["program"] = program
    _PIPELINE["vao"] = vao
    _PIPELINE["vbo"] = vbo
    _PIPELINE["ebo"] = ebo


def render_frame(scene_frame: SceneFrame) -> Image.Image:
    """Render one scene frame through the persistent EGL pipeline."""
    width, height = scene_frame.output_size
    if not init_pipeline(width, height):
        raise RuntimeError("GPU EGL initialization failed")

    if not _bind_pipeline_current():
        raise RuntimeError("GPU EGL context bind failed")

    program = _PIPELINE["program"]
    vao = _PIPELINE["vao"]

    glViewport(0, 0, width, height)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_DEPTH_TEST)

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
    _upload_and_draw_layers(scene_frame, locations, textures_to_delete)

    glFinish()
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    image = Image.frombytes("RGBA", (width, height), pixels)
    return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def _upload_and_draw_layers(
    scene_frame: SceneFrame,
    locations: dict[str, Any],
    textures_to_delete: list[int],
) -> None:
    """Bind every visible layer texture, draw it, then free transient ones."""
    try:
        for layer in scene_frame.layers:
            if not layer.visible:
                continue
            texture_size = _bind_layer_texture(layer, textures_to_delete)
            _draw_scene_layer(scene_frame, layer, locations, texture_size)
    finally:
        if textures_to_delete:
            glDeleteTextures(textures_to_delete)


def release() -> None:
    """Release cached textures, GL objects, and the EGL context safely."""
    _release_current_thread_binding()
    _release_texture_cache()
    _release_quad_buffers()
    _release_egl_context()

    _PIPELINE["initialized"] = False
    _PIPELINE["bound_thread_id"] = None


def _release_texture_cache() -> None:
    """Delete cached textures and clear texture maps."""
    if not _TEXTURE_CACHE:
        return
    try:
        glDeleteTextures(list(_TEXTURE_CACHE.values()))
    except (RuntimeError, OSError, TypeError, ValueError):
        pass
    _TEXTURE_CACHE.clear()
    _TEXTURE_SIZES.clear()


def _release_quad_buffers() -> None:
    """Delete VAO, VBO, EBO, and shader program."""
    for handle, deleter in (
        (_PIPELINE["vao"], glDeleteVertexArrays),
        (_PIPELINE["vbo"], glDeleteBuffers),
        (_PIPELINE["ebo"], glDeleteBuffers),
        (_PIPELINE["program"], glDeleteProgram),
    ):
        _delete_gl_resource(handle, deleter)
    _PIPELINE["vao"] = None
    _PIPELINE["vbo"] = None
    _PIPELINE["ebo"] = None
    _PIPELINE["program"] = None


def _delete_gl_resource(handle: object | None, deleter) -> None:
    """Safely call a GL deleter with the correct signature."""
    if handle is None:
        return
    try:
        if deleter is glDeleteProgram:
            deleter(handle)
        else:
            deleter(1, [handle])
    except (RuntimeError, OSError, TypeError, ValueError):
        pass


def _release_egl_context() -> None:
    """Unbind, destroy surface, and destroy EGL context."""
    display = _PIPELINE["display"]
    context = _PIPELINE["context"]
    surface = _PIPELINE["surface"]
    if context is None or display is None:
        return
    try:
        eglMakeCurrent(display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
        if surface is not None:
            eglDestroySurface(display, surface)
        eglDestroyContext(display, context)
    except (RuntimeError, OSError, TypeError, ValueError):
        pass
    _PIPELINE["surface"] = None
    _PIPELINE["context"] = None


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


def _build_quad_geometry(
    context: Any, program: Any
) -> tuple[object, object, object]:
    """Create the ModernGL quad vertex array with its backing buffers."""
    vertices, indices = _quad_geometry_arrays()
    vertex_buffer = context.buffer(vertices.tobytes())
    index_buffer = context.buffer(indices.tobytes())
    vertex_array = context.vertex_array(
        program,
        [(vertex_buffer, "3f 2f", "in_position", "in_uv")],
        index_buffer,
    )
    return vertex_array, vertex_buffer, index_buffer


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


def _bind_layer_texture(
    layer: SceneLayer, textures_to_delete: list[int]
) -> tuple[int, int]:
    """Bind the cached layer texture or upload it, returning its pixel size."""
    cache_key = _texture_cache_key(layer)

    if cache_key and cache_key in _TEXTURE_CACHE:
        glBindTexture(GL_TEXTURE_2D, _TEXTURE_CACHE[cache_key])
        return _TEXTURE_SIZES[cache_key]

    image = load_layer_texture(layer)
    tex = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tex)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexImage2D(
        GL_TEXTURE_2D,
        0,
        GL_RGBA,
        image.width,
        image.height,
        0,
        GL_RGBA,
        GL_UNSIGNED_BYTE,
        image.tobytes(),
    )
    if cache_key:
        _TEXTURE_CACHE[cache_key] = tex
        _TEXTURE_SIZES[cache_key] = image.size
    else:
        textures_to_delete.append(tex)
    return image.size


def _texture_cache_key(layer: SceneLayer) -> str | None:
    """Build the dedupe key from the texture path or embedded image data.

    Animated layers produce a unique ``texture_path`` per frame (containing
    the frame index), so the path is the most reliable cache key.  Falling
    back to ``id(image_data)`` is only used for static layers that have no
    texture path.  Using ``id()`` for animated layers caused cache
    collisions when LRU-recycled Image objects reused memory addresses,
    resulting in frozen or flickering frames.
    """
    if layer.texture_path:
        return f"{layer.layer_id}_{layer.texture_path}"
    if layer.image_data is not None:
        return f"{layer.layer_id}_{id(layer.image_data)}"
    return None


def _draw_scene_layer(
    scene_frame: SceneFrame,
    layer: SceneLayer,
    locations: dict[str, Any],
    texture_size: tuple[int, int],
) -> None:
    """Upload per-layer model matrices and draw its textured quad."""
    model = layer_model_matrix(layer, texture_size[0], texture_size[1])
    glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
    glUniform1i(
        locations["clip_enabled"],
        int(scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN),
    )
    if scene_frame.clip_bounds is not None:
        glUniform4f(locations["clip_bounds"], *scene_frame.clip_bounds)
    glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)


def _render_moderngl_layers(
    moderngl: Any,
    context: Any,
    program: Any,
    vertex_array: Any,
    scene_frame: SceneFrame,
    to_cleanup: list[object],
) -> None:
    """Upload, transform, and draw every visible layer quad."""
    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        image = load_layer_texture(layer)
        texture = context.texture(image.size, 4, image.tobytes())
        to_cleanup.append(texture)
        texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        texture.use(0)
        width_px, height_px = image.size
        model = layer_model_matrix(layer, width_px, height_px)
        program["model"].write(model.T.tobytes())
        program["clip_enabled"].value = int(
            scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN
        )
        program["source_texture"].value = 0
        vertex_array.render(moderngl.TRIANGLES)
