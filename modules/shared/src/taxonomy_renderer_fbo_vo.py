"""Stateless FBO accumulation GL helpers for GPU motion-blur (RENDER-13 option 1).

The two shader-pass runners (accumulation and gamma resolve) are stateless:
every GL handle is passed as a parameter and the functions issue commands
against the context the caller already made current. The process-global FBO
state (ids, active flag) and ``render_batch_accumulated`` stay in
``modules.renderer.src.utility_gpu_rasterizer``.

The home is taxonomy for the same AES201 reason as the other GL helpers in
``taxonomy_renderer_gl_vo``: a utility may not import a sibling utility, so a
stateless helper the rasterizer calls has no legal utility home.
"""

from __future__ import annotations

import ctypes

import numpy as np

# On headless CI runners (no GPU, no display) PyOpenGL's platform probe
# raises AttributeError at import time.  Stub out every symbol so the
# module degrades gracefully; the container layer already checks
# _gpu_import_ok and falls back to the Pillow software rasterizer.
try:
    from OpenGL.GL import (
        GL_ARRAY_BUFFER,
        GL_BLEND,
        GL_CLAMP_TO_EDGE,
        GL_COLOR_ATTACHMENT0,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_ELEMENT_ARRAY_BUFFER,
        GL_FLOAT,
        GL_FRAGMENT_SHADER,
        GL_FRAMEBUFFER,
        GL_LINEAR,
        GL_RGBA,
        GL_RGBA8,
        GL_RGBA32F,
        GL_STATIC_DRAW,
        GL_TEXTURE0,
        GL_TEXTURE1,
        GL_TEXTURE_2D,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_TEXTURE_WRAP_S,
        GL_TEXTURE_WRAP_T,
        GL_TRIANGLES,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
        GL_VERTEX_SHADER,
        glActiveTexture,
        glAttachShader,
        glBindBuffer,
        glBindFramebuffer,
        glBindTexture,
        glBindVertexArray,
        glBufferData,
        glClear,
        glClearColor,
        glCreateProgram,
        glDeleteShader,
        glDetachShader,
        glDisable,
        glDrawElements,
        glEnableVertexAttribArray,
        glFinish,
        glFramebufferTexture2D,
        glGenBuffers,
        glGenFramebuffers,
        glGenTextures,
        glGenVertexArrays,
        glGetAttribLocation,
        glGetUniformLocation,
        glLinkProgram,
        glReadPixels,
        glTexImage2D,
        glTexParameteri,
        glUniform1f,
        glUniform1i,
        glUseProgram,
        glViewport,
        shaders,
    )
    _fbo_gl_import_ok = True
except (ImportError, AttributeError):
    _fbo_gl_import_ok = False
    GL_ARRAY_BUFFER = GL_BLEND = GL_CLAMP_TO_EDGE = None
    GL_COLOR_ATTACHMENT0 = GL_COLOR_BUFFER_BIT = None
    GL_DEPTH_TEST = GL_ELEMENT_ARRAY_BUFFER = None
    GL_FLOAT = GL_FRAGMENT_SHADER = GL_FRAMEBUFFER = None
    GL_LINEAR = GL_RGBA = GL_RGBA8 = None
    GL_RGBA32F = GL_STATIC_DRAW = GL_TEXTURE0 = None
    GL_TEXTURE1 = GL_TEXTURE_2D = GL_TEXTURE_MAG_FILTER = None
    GL_TEXTURE_MIN_FILTER = GL_TEXTURE_WRAP_S = None
    GL_TEXTURE_WRAP_T = GL_TRIANGLES = GL_UNSIGNED_BYTE = None
    GL_UNSIGNED_INT = GL_VERTEX_SHADER = None
    glActiveTexture = glAttachShader = None
    glBindBuffer = glBindFramebuffer = None
    glBindTexture = glBindVertexArray = None
    glBufferData = glClear = glClearColor = None
    glCreateProgram = glDeleteShader = None
    glDetachShader = glDisable = glDrawElements = None
    glEnableVertexAttribArray = glFinish = None
    glFramebufferTexture2D = glGenBuffers = None
    glGenFramebuffers = glGenTextures = None
    glGenVertexArrays = glGetAttribLocation = None
    glGetUniformLocation = glLinkProgram = None
    glReadPixels = glTexImage2D = glTexParameteri = None
    glUniform1f = glUniform1i = glUseProgram = None
    glViewport = None
    shaders = None
from PIL import Image

ACCUM_VERTEX_SHADER = """
#version 330 core
layout (location = 0) in vec2 in_uv;
out vec2 uv;
void main() {
    uv = in_uv;
    gl_Position = vec4(in_uv * 2.0 - 1.0, 0.0, 1.0);
}
"""

ACCUM_FRAGMENT_SHADER = """
#version 330 core
in vec2 uv;
out vec4 frag_color;
uniform sampler2D accum_src;
uniform sampler2D sample;
uniform float weight;
void main() {
    vec4 acc = texture(accum_src, uv);
    vec4 smp = texture(sample, uv);
    vec3 lin = pow(smp.rgb / 255.0, vec3(2.2));
    frag_color.rgb = acc.rgb + lin * weight;
    frag_color.a = acc.a + smp.a * weight;
}
"""

RESOLVE_FRAGMENT_SHADER = """
#version 330 core
in vec2 uv;
out vec4 frag_color;
uniform sampler2D accum_src;
void main() {
    vec4 acc = texture(accum_src, uv);
    frag_color.rgb = pow(clamp(acc.rgb, 0.0, 1.0), vec3(1.0 / 2.2)) * 255.0;
    frag_color.a = clamp(acc.a, 0.0, 1.0) * 255.0;
}
"""


class RendererFboHelper:
    """Namespace class holding the stateless FBO accumulation GL helpers."""

    @staticmethod
    def _compile_program(vertex_source: str, fragment_source: str) -> int:
        """Compile and link a shader pair, skipping PyOpenGL's validate step.

        ``shaders.compileProgram`` calls ``glValidateProgram`` and raises on a
        non-zero validate status.  AMD drivers report validate failure (status 0)
        even for correctly linked programs, so we link manually without the
        validate gate.
        """
        vs = int(shaders.compileShader(vertex_source, GL_VERTEX_SHADER))
        fs = int(shaders.compileShader(fragment_source, GL_FRAGMENT_SHADER))
        prog = int(glCreateProgram())
        glAttachShader(prog, vs)
        glAttachShader(prog, fs)
        glLinkProgram(prog)
        glDetachShader(prog, vs)
        glDetachShader(prog, fs)
        glDeleteShader(vs)
        glDeleteShader(fs)
        return prog

    @staticmethod
    def create_accum_fbo_pair(
        width: int, height: int
    ) -> tuple[list[int], list[int], int, int, int, int, int, int, int]:
        """Create float32 accum FBOs, a uint8 sample FBO, and both shader programs.

        Returns ``(fbo_ids, tex_ids, sample_fbo, sample_tex, accum_prog,
        resolve_prog, vao, vbo, ebo)``.
        """
        accum_fbo_ids = [0, 0]
        accum_tex_ids = [0, 0]
        for i in range(2):
            accum_tex_ids[i] = int(glGenTextures(1))
            glBindTexture(GL_TEXTURE_2D, accum_tex_ids[i])
            glTexImage2D(
                GL_TEXTURE_2D, 0, GL_RGBA32F, width, height, 0, GL_RGBA, GL_FLOAT, None
            )
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            glBindTexture(GL_TEXTURE_2D, 0)

            accum_fbo_ids[i] = int(glGenFramebuffers(1))
            glBindFramebuffer(GL_FRAMEBUFFER, accum_fbo_ids[i])
            glFramebufferTexture2D(
                GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, accum_tex_ids[i], 0
            )

        sample_tex = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, sample_tex)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA8,
            width,
            height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            None,
        )
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glBindTexture(GL_TEXTURE_2D, 0)

        sample_fbo = int(glGenFramebuffers(1))
        glBindFramebuffer(GL_FRAMEBUFFER, sample_fbo)
        glFramebufferTexture2D(
            GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, sample_tex, 0
        )

        accum_prog = RendererFboHelper._compile_program(
            ACCUM_VERTEX_SHADER, ACCUM_FRAGMENT_SHADER
        )
        resolve_prog = RendererFboHelper._compile_program(
            ACCUM_VERTEX_SHADER, RESOLVE_FRAGMENT_SHADER
        )

        vertices = np.array(
            [
                -1.0,
                -1.0,
                0.0,
                0.0,
                1.0,
                -1.0,
                1.0,
                0.0,
                1.0,
                1.0,
                1.0,
                1.0,
                -1.0,
                1.0,
                0.0,
                1.0,
            ],
            dtype=np.float32,
        )
        indices = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
        vao = int(glGenVertexArrays(1))
        glBindVertexArray(vao)
        vbo = int(glGenBuffers(1))
        glBindBuffer(GL_ARRAY_BUFFER, vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        ebo = int(glGenBuffers(1))
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
        uv_loc = int(glGetAttribLocation(accum_prog, "in_uv"))
        if uv_loc >= 0:
            glEnableVertexAttribArray(uv_loc)
            # Use the raw binding to skip PyOpenGL's contextdata pointer store;
            # see _set_vbo_pointer in taxonomy_renderer_gl_vo for the rationale.
            from OpenGL.raw.GL.VERSION.GL_2_0 import (
                glVertexAttribPointer as _raw_vptr,
            )

            _raw_vptr(uv_loc, 2, GL_FLOAT, False, 16, ctypes.c_void_p(8))
        glBindVertexArray(0)

        for fbo in accum_fbo_ids:
            glBindFramebuffer(GL_FRAMEBUFFER, fbo)
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glClear(GL_COLOR_BUFFER_BIT)
        glBindFramebuffer(GL_FRAMEBUFFER, 0)

        return (
            accum_fbo_ids,
            accum_tex_ids,
            sample_fbo,
            sample_tex,
            accum_prog,
            resolve_prog,
            vao,
            vbo,
            ebo,
        )

    @staticmethod
    def run_accum_shader(
        accum_prog: int,
        accum_fbo_ids: list[int],
        accum_tex_ids: list[int],
        vao: int,
        src_index: int,
        dst_index: int,
        sample_tex: int,
        weight: float,
        width: int,
        height: int,
    ) -> None:
        """Run the accumulation shader: accum[src] + sample -> accum[dst]."""
        glDisable(GL_BLEND)
        glDisable(GL_DEPTH_TEST)
        glUseProgram(accum_prog)
        glBindVertexArray(vao)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, accum_tex_ids[src_index])
        glUniform1i(glGetUniformLocation(accum_prog, "accum_src"), 0)
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, sample_tex)
        glUniform1i(glGetUniformLocation(accum_prog, "sample"), 1)
        glActiveTexture(GL_TEXTURE0)
        glUniform1f(glGetUniformLocation(accum_prog, "weight"), weight)
        glBindFramebuffer(GL_FRAMEBUFFER, accum_fbo_ids[dst_index])
        glViewport(0, 0, width, height)
        glClear(GL_COLOR_BUFFER_BIT)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

    @staticmethod
    def run_resolve_shader(
        resolve_prog: int,
        accum_tex_ids: list[int],
        vao: int,
        accum_index: int,
        sample_fbo: int,
        width: int,
        height: int,
    ) -> Image.Image:
        """Run the resolve shader and read back the final sRGB uint8 image."""
        glDisable(GL_BLEND)
        glDisable(GL_DEPTH_TEST)
        glUseProgram(resolve_prog)
        glBindVertexArray(vao)
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, accum_tex_ids[accum_index])
        glUniform1i(glGetUniformLocation(resolve_prog, "accum_src"), 0)
        glBindFramebuffer(GL_FRAMEBUFFER, sample_fbo)
        glViewport(0, 0, width, height)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        glFinish()
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


# Module-level aliases so existing call sites keep working unchanged.
create_accum_fbo_pair = RendererFboHelper.create_accum_fbo_pair
run_accum_shader = RendererFboHelper.run_accum_shader
run_resolve_shader = RendererFboHelper.run_resolve_shader


__all__ = [
    "ACCUM_FRAGMENT_SHADER",
    "ACCUM_VERTEX_SHADER",
    "RESOLVE_FRAGMENT_SHADER",
    "RendererFboHelper",
    "create_accum_fbo_pair",
    "run_accum_shader",
    "run_resolve_shader",
]
