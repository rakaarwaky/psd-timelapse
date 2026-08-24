"""GPU-accelerated offscreen 2.5D plane rasterization via EGL and OpenGL."""

import ctypes
import os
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
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
)


def normalize(vector: np.ndarray) -> np.ndarray:
    length = float(np.linalg.norm(vector))
    if length <= 1e-9:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def look_at(camera: CameraState) -> np.ndarray:
    position = np.array(
        [camera.position.x, camera.position.y, camera.position.z],
        dtype=np.float32,
    )
    target = np.array(
        [camera.target.x, camera.target.y, camera.target.z],
        dtype=np.float32,
    )
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = normalize(target - position)
    right = normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
    width, height = output_size
    aspect = width / height
    field_of_view = 2.0 * np.arctan(36.0 / (2.0 * camera.focal_length))
    focal = 1.0 / np.tan(field_of_view / 2.0)
    near = camera.near_clip
    far = camera.far_clip
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = focal / aspect
    matrix[1, 1] = focal
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2.0 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    return matrix


def translation(position: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def scale(scale_vec: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale_vec
    return matrix


def rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [
            [1, 0, 0, 0],
            [0, np.cos(rx), -np.sin(rx), 0],
            [0, np.sin(rx), np.cos(rx), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [
            [np.cos(ry), 0, np.sin(ry), 0],
            [0, 1, 0, 0],
            [-np.sin(ry), 0, np.cos(ry), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [
            [np.cos(rz), -np.sin(rz), 0, 0],
            [np.sin(rz), np.cos(rz), 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix


def load_layer_texture(layer: SceneLayer) -> Image.Image:
    if getattr(layer, "image_data", None) is not None and isinstance(
        layer.image_data, Image.Image
    ):
        return (
            layer.image_data.convert("RGBA")
            if layer.image_data.mode != "RGBA"
            else layer.image_data.copy()
        )
    if layer.texture_path and os.path.exists(layer.texture_path):
        try:
            return Image.open(layer.texture_path).convert("RGBA")
        except (OSError, ValueError):
            pass
    return Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def release_gl_resource(resource: object | None) -> None:
    """Safely release ModernGL OpenGL resources."""
    release = getattr(resource, "release", None)
    if callable(release):
        try:
            release()
        except (AttributeError, RuntimeError):
            return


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
    width, height = scene_frame.output_size
    context = None
    color = None
    depth = None
    framebuffer = None
    program = None
    vertex_buffer = None
    index_buffer = None
    vertex_array = None
    textures: list[object] = []
    try:
        context = moderngl.create_standalone_context(require=330)
        color = context.texture((width, height), 4)
        depth = context.depth_renderbuffer((width, height))
        framebuffer = context.framebuffer(
            color_attachments=[color], depth_attachment=depth
        )
        framebuffer.use()
        context.viewport = (0, 0, width, height)
        context.enable(moderngl.BLEND | moderngl.DEPTH_TEST)
        context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        framebuffer.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        program = context.program(
            vertex_shader=VERTEX_SHADER,
            fragment_shader=FRAGMENT_SHADER,
        )
        vertices = np.array(
            [
                -0.5, -0.5, 0.0, 0.0, 0.0,
                 0.5, -0.5, 0.0, 1.0, 0.0,
                 0.5,  0.5, 0.0, 1.0, 1.0,
                -0.5,  0.5, 0.0, 0.0, 1.0,
            ],
            dtype=np.float32,
        )
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
        vertex_buffer = context.buffer(vertices.tobytes())
        index_buffer = context.buffer(indices.tobytes())
        vertex_array = context.vertex_array(
            program,
            [(vertex_buffer, "3f 2f", "in_position", "in_uv")],
            index_buffer,
        )
        view = look_at(scene_frame.camera)
        proj = perspective(scene_frame.camera, scene_frame.output_size)
        program["view"].write(view.T.tobytes())
        program["projection"].write(proj.T.tobytes())
        if scene_frame.clip_bounds is not None:
            program["clip_bounds"].value = scene_frame.clip_bounds

        for layer in scene_frame.layers:
            if not layer.visible:
                continue
            image = load_layer_texture(layer)
            texture = context.texture(image.size, 4, image.tobytes())
            textures.append(texture)
            texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
            texture.use(0)
            width_px, height_px = image.size
            transform = layer.transform
            model = (
                translation((transform.position.x, transform.position.y, transform.position.z))
                @ rotation_xyz((transform.rotation.x, transform.rotation.y, transform.rotation.z))
                @ scale((width_px * transform.scale.x, height_px * transform.scale.y, transform.scale.z))
            )
            program["model"].write(model.T.tobytes())
            program["clip_enabled"].value = int(
                scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN
            )
            program["source_texture"].value = 0
            vertex_array.render(moderngl.TRIANGLES)

        pixels = framebuffer.read(components=4, alignment=1)
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    finally:
        for resource in reversed(textures):
            release_gl_resource(resource)
        for resource in (
            vertex_array,
            index_buffer,
            vertex_buffer,
            program,
            framebuffer,
            depth,
            color,
            context,
        ):
            release_gl_resource(resource)


# ─── Module-level EGL/OpenGL pipeline state ─────────────────
_DISPLAY: object | None = None
_CONTEXT: object | None = None
_SURFACE: object | None = None
_PROGRAM: object | None = None
_VAO: object | None = None
_VBO: object | None = None
_EBO: object | None = None
_SIZE: tuple[int, int] = (0, 0)
_INITIALIZED: bool = False
_TEXTURE_CACHE: dict[str, int] = {}
_TEXTURE_SIZES: dict[str, tuple[int, int]] = {}


def init_pipeline(width: int, height: int) -> bool:
    """Initialize the offscreen EGL context and shader pipeline once."""
    global _CONTEXT, _DISPLAY, _EBO, _PROGRAM, _SIZE, _SURFACE, _VBO, _VAO
    global _INITIALIZED


    if _INITIALIZED and _SIZE == (width, height):
        return True
    release()

    try:
        display = eglGetDisplay(EGL_DEFAULT_DISPLAY)
        if not eglInitialize(display, None, None):
            return False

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
            return False

        ctx = eglCreateContext(display, configs[0], EGL_NO_CONTEXT, None)
        if ctx == EGL_NO_CONTEXT:
            return False

        pbuf_attribs = (EGLint * 5)(
            EGL_WIDTH, width, EGL_HEIGHT, height, EGL_NONE
        )
        surface = eglCreatePbufferSurface(display, configs[0], pbuf_attribs)
        if surface == EGL_NO_SURFACE:
            return False
        if not eglMakeCurrent(display, surface, surface, ctx):
            return False

        program = shaders.compileProgram(
            shaders.compileShader(VERTEX_SHADER, GL_VERTEX_SHADER),
            shaders.compileShader(FRAGMENT_SHADER, GL_FRAGMENT_SHADER),
        )
        vao, vbo, ebo = _create_quad_buffers(program)

        _DISPLAY = display
        _CONTEXT = ctx
        _SURFACE = surface
        _PROGRAM = program
        _VAO = vao
        _VBO = vbo
        _EBO = ebo
        _SIZE = (width, height)
        _INITIALIZED = True
        return True
    except (RuntimeError, OSError, TypeError, ValueError, ImportError):
        release()
        return False


def render_frame(scene_frame: SceneFrame) -> Image.Image:
    """Render one scene frame through the persistent EGL pipeline."""
    width, height = scene_frame.output_size
    if not init_pipeline(width, height):
        raise RuntimeError("GPU EGL initialization failed")

    eglMakeCurrent(_DISPLAY, _SURFACE, _SURFACE, _CONTEXT)
    glViewport(0, 0, width, height)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_DEPTH_TEST)

    glUseProgram(_PROGRAM)
    glBindVertexArray(_VAO)

    view = look_at(scene_frame.camera)
    projection = perspective(scene_frame.camera, scene_frame.output_size)
    locations = shader_uniform_locations(_PROGRAM)

    glUniform1i(locations["source_texture"], 0)
    glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
    glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)
    glClearColor(0.0, 0.0, 0.0, 0.0)
    glClear(int(GL_COLOR_BUFFER_BIT) | int(GL_DEPTH_BUFFER_BIT))

    textures_to_delete: list[int] = []
    try:
        for layer in scene_frame.layers:
            if not layer.visible:
                continue
            texture_size = _bind_layer_texture(layer, textures_to_delete)
            _draw_scene_layer(scene_frame, layer, locations, texture_size)
    finally:
        if textures_to_delete:
            glDeleteTextures(textures_to_delete)

    glFinish()
    pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
    if not isinstance(pixels, bytes):
        raise TypeError("glReadPixels did not return raw RGBA pixel data")
    image = Image.frombytes("RGBA", (width, height), pixels)
    return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def release() -> None:
    """Release cached textures, GL objects, and the EGL context safely."""
    global _INITIALIZED

    _release_texture_cache()
    _release_quad_buffers()
    _release_egl_context()

    _INITIALIZED = False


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
    global _VAO, _VBO, _EBO, _PROGRAM
    for handle, deleter in (
        (_VAO, glDeleteVertexArrays),
        (_VBO, glDeleteBuffers),
        (_EBO, glDeleteBuffers),
        (_PROGRAM, glDeleteProgram),
    ):
        _delete_gl_resource(handle, deleter)
    _VAO = None
    _VBO = None
    _EBO = None
    _PROGRAM = None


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
    global _CONTEXT, _SURFACE
    if _CONTEXT is None or _DISPLAY is None:
        return
    try:
        eglMakeCurrent(_DISPLAY, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT)
        if _SURFACE is not None:
            eglDestroySurface(_DISPLAY, _SURFACE)
        eglDestroyContext(_DISPLAY, _CONTEXT)
    except (RuntimeError, OSError, TypeError, ValueError):
        pass
    _SURFACE = None
    _CONTEXT = None


def _create_quad_buffers(program: object) -> tuple[object, object, object]:
    """Compile the fullscreen quad VAO/VBO/EBO bound to one shader program."""
    vertices = np.array(
        [
            -0.5, -0.5, 0.0, 0.0, 0.0,
             0.5, -0.5, 0.0, 1.0, 0.0,
             0.5,  0.5, 0.0, 1.0, 1.0,
            -0.5,  0.5, 0.0, 0.0, 1.0,
        ],
        dtype=np.float32,
    )
    indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)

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
    cache_key = None
    if layer.image_data is not None:
        cache_key = f"{layer.layer_id}_{id(layer.image_data)}"
    elif layer.texture_path:
        cache_key = f"{layer.layer_id}_{layer.texture_path}"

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


def _draw_scene_layer(
    scene_frame: SceneFrame,
    layer: SceneLayer,
    locations: dict[str, Any],
    texture_size: tuple[int, int],
) -> None:
    """Upload per-layer model matrices and draw its textured quad."""
    t = layer.transform
    width_px, height_px = texture_size
    model = (
        translation((t.position.x, t.position.y, t.position.z))
        @ rotation_xyz((t.rotation.x, t.rotation.y, t.rotation.z))
        @ scale((width_px * t.scale.x, height_px * t.scale.y, t.scale.z))
    )
    glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
    clip_enabled = int(
        scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN
    )
    glUniform1i(locations["clip_enabled"], clip_enabled)
    if scene_frame.clip_bounds is not None:
        glUniform4f(locations["clip_bounds"], *scene_frame.clip_bounds)
    glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

