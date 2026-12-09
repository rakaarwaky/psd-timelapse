"""Stateless OpenGL primitives for the GPU rasterizer.

Fullscreen-quad vertex/index data, VAO/VBO/EBO creation, shader uniform
location lookup and the textured draw call for one layer. Each function is
passed everything it needs — the shader program, the uniform locations, the
layer — and returns handles or issues GL commands against the context the
caller already made current, so no pipeline state lives here.

The home is taxonomy for the same AES201 reason as the EGL acquisition
helpers: a utility may not import a sibling utility, so a stateless helper the
rasterizer calls has no legal utility home. The process-global ``_PIPELINE``,
its lock and its texture cache stay in
``modules.renderer.src.utility_gpu_rasterizer``, which imports this module.
"""

from __future__ import annotations

import ctypes
from typing import Any, ClassVar, cast

import numpy as np

# On headless CI runners (no GPU, no display) PyOpenGL's platform probe
# raises AttributeError at import time.  Stub out every symbol so the
# module degrades gracefully; the container layer already checks
# _gl_import_ok and falls back to the Pillow software rasterizer.
try:
    from OpenGL.GL import (
        GL_ARRAY_BUFFER,
        GL_ELEMENT_ARRAY_BUFFER,
        GL_FALSE,
        GL_FLOAT,
        GL_STATIC_DRAW,
        GL_TRIANGLES,
        GL_TRUE,
        GL_UNSIGNED_INT,
        glBindBuffer,
        glBindVertexArray,
        glBufferData,
        glDrawElements,
        glEnableVertexAttribArray,
        glGenBuffers,
        glGenVertexArrays,
        glGetAttribLocation,
        glGetUniformLocation,
        glUniformMatrix4fv,
    )
    _gl_import_ok = True
except (ImportError, AttributeError):
    _gl_import_ok = False
    GL_ARRAY_BUFFER = GL_ELEMENT_ARRAY_BUFFER = None
    GL_FALSE = GL_FLOAT = GL_STATIC_DRAW = None
    GL_TRIANGLES = GL_TRUE = GL_UNSIGNED_INT = None
    glBindBuffer = glBindVertexArray = None
    glBufferData = glDrawElements = None
    glEnableVertexAttribArray = glGenBuffers = None
    glGenVertexArrays = glGetAttribLocation = None
    glGetUniformLocation = glUniformMatrix4fv = None

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_vo import layer_model_matrix


class RendererGlHelper:
    """Namespace class holding the stateless OpenGL primitives."""

    # AES404-exception (RENDER-07): process-global GL uniform-location cache.
    # ``glGetUniformLocation`` is a driver round-trip; calling it every frame
    # for the same program wastes ~40–80 µs × 4 uniforms × N frames.
    # The program id is the key; locations are valid for the program's life.
    # Unknown uniform names resolve to the GL sentinel (-1) and are cached
    # alongside the valid ones, so each program pays the round-trip at most
    # once.
    _UNIFORM_LOC_CACHE: ClassVar[dict[int, dict[str, int]]] = {}

    @staticmethod
    def shader_uniform_locations(program: object) -> dict[str, Any]:
        """Resolve shader uniform locations, cached per program id."""
        key = int(cast("int | float", program))
        cached = RendererGlHelper._UNIFORM_LOC_CACHE.get(key)
        if cached is not None:
            return cached
        names = (
            "view",
            "projection",
            "model",
            "source_texture",
            "base_texture",
            "canvas_size",
            "accum_src",
            "sample",
            "weight",
        )
        locs = {name: glGetUniformLocation(program, name) for name in names}
        RendererGlHelper._UNIFORM_LOC_CACHE[key] = locs
        return locs

    @staticmethod
    def _quad_geometry_arrays() -> tuple[np.ndarray, np.ndarray]:
        """Return the shared fullscreen-quad vertex and index arrays."""
        vertices = np.array(
            [
                -0.5,
                -0.5,
                0.0,
                0.0,
                0.0,
                0.5,
                -0.5,
                0.0,
                1.0,
                0.0,
                0.5,
                0.5,
                0.0,
                1.0,
                1.0,
                -0.5,
                0.5,
                0.0,
                0.0,
                1.0,
            ],
            dtype=np.float32,
        )
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
        return vertices, indices

    @staticmethod
    def _set_vbo_pointer(index: int, size: int, stride: int, offset: int) -> None:
        """Bind a VBO-relative vertex attribute pointer via the raw C binding.

        PyOpenGL's high-level ``glVertexAttribPointer`` wrapper caches the
        pointer array in a per-context contextdata store, and resolving the
        current context requires PyOpenGL's platform layer to see a live
        context binding on the calling thread. The EGL pipeline is probed on
        the main thread and released before the render worker thread binds it,
        so a re-init that runs before the worker rebinds fails to refresh the
        store, and the wrapper raises
        "Attempt to retrieve context when no valid context".
        The raw C binding skips the store; the GL call itself is unchanged.
        """
        from OpenGL.raw.GL.VERSION.GL_2_0 import glVertexAttribPointer as _raw_vptr

        _raw_vptr(index, size, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(offset))

    @staticmethod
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
        _set_vbo_pointer(pos_loc, 3, 5 * 4, 0)
        glEnableVertexAttribArray(uv_loc)
        _set_vbo_pointer(uv_loc, 2, 5 * 4, 3 * 4)
        return vao, vbo, ebo

    @staticmethod
    def _draw_scene_layer(
        layer: SceneLayer,
        locations: dict[str, Any],
        texture_size: tuple[int, int],
    ) -> None:
        """Render one textured quad layer using its model transform matrix."""
        model = layer_model_matrix(layer, texture_size[0], texture_size[1])
        glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)


# Module-level aliases so existing call sites keep working unchanged.
shader_uniform_locations = RendererGlHelper.shader_uniform_locations
_quad_geometry_arrays = RendererGlHelper._quad_geometry_arrays
_create_quad_buffers = RendererGlHelper._create_quad_buffers
_draw_scene_layer = RendererGlHelper._draw_scene_layer
_set_vbo_pointer = RendererGlHelper._set_vbo_pointer

__all__ = [
    "RendererGlHelper",
    "_create_quad_buffers",
    "_draw_scene_layer",
    "_quad_geometry_arrays",
    "shader_uniform_locations",
]
