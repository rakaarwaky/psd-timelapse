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
# _fbo_gl_import_ok and falls back to the Pillow software rasterizer.
try:
    from OpenGL.GL import (
        GL_ARRAY_BUFFER,
        GL_BLEND,
        GL_CLAMP_TO_EDGE,
        GL_COLOR_ATTACHMENT0,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_DRAW_FRAMEBUFFER,
        GL_DST_COLOR,
        GL_ELEMENT_ARRAY_BUFFER,
        GL_FLOAT,
        GL_FRAGMENT_SHADER,
        GL_FRAMEBUFFER,
        GL_LEQUAL,
        GL_LINEAR,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_ONE_MINUS_SRC_COLOR,
        GL_READ_FRAMEBUFFER,
        GL_RGBA,
        GL_RGBA8,
        GL_RGBA32F,
        GL_SRC_ALPHA,
        GL_SRC_COLOR,
        GL_STATIC_DRAW,
        GL_TEXTURE0,
        GL_TEXTURE1,
        GL_TEXTURE_2D,
        GL_TEXTURE_MAG_FILTER,
        GL_TEXTURE_MIN_FILTER,
        GL_TEXTURE_WRAP_S,
        GL_TEXTURE_WRAP_T,
        GL_TRIANGLES,
        GL_TRUE,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
        GL_VERTEX_SHADER,
        glActiveTexture,
        glAttachShader,
        glBindBuffer,
        glBindFramebuffer,
        glBindTexture,
        glBindVertexArray,
        glBlendFunc,
        glBlitFramebuffer,
        glBufferData,
        glClear,
        glClearColor,
        glCreateProgram,
        glDeleteFramebuffers,
        glDeleteShader,
        glDeleteTextures,
        glDepthFunc,
        glDetachShader,
        glDisable,
        glDrawElements,
        glEnable,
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
        glUniform2f,
        glUniformMatrix4fv,
        glUseProgram,
        glViewport,
        shaders,
    )

    _fbo_gl_import_ok = True
except (ImportError, AttributeError):
    _fbo_gl_import_ok = False
    GL_ARRAY_BUFFER = GL_BLEND = GL_CLAMP_TO_EDGE = None
    GL_COLOR_ATTACHMENT0 = GL_COLOR_BUFFER_BIT = None
    GL_DEPTH_TEST = GL_DST_COLOR = None
    GL_DRAW_FRAMEBUFFER = None
    GL_ELEMENT_ARRAY_BUFFER = None
    GL_FLOAT = GL_FRAGMENT_SHADER = GL_FRAMEBUFFER = None
    GL_LEQUAL = None
    GL_LINEAR = None
    GL_ONE_MINUS_SRC_ALPHA = GL_ONE_MINUS_SRC_COLOR = None
    GL_READ_FRAMEBUFFER = None
    GL_RGBA = GL_RGBA8 = None
    GL_RGBA32F = None
    GL_SRC_ALPHA = GL_SRC_COLOR = None
    GL_STATIC_DRAW = GL_TEXTURE0 = None
    GL_TEXTURE1 = GL_TEXTURE_2D = GL_TEXTURE_MAG_FILTER = None
    GL_TEXTURE_MIN_FILTER = GL_TEXTURE_WRAP_S = None
    GL_TEXTURE_WRAP_T = GL_TRIANGLES = GL_UNSIGNED_BYTE = None
    GL_TRUE = None
    GL_UNSIGNED_INT = GL_VERTEX_SHADER = None
    glActiveTexture = glAttachShader = None
    glBindBuffer = glBindFramebuffer = None
    glBindTexture = glBindVertexArray = None
    glBlitFramebuffer = None
    glBlendFunc = None
    glBufferData = glClear = glClearColor = None
    glCreateProgram = glDeleteFramebuffers = None
    glDeleteShader = glDeleteTextures = None
    glDetachShader = glDisable = glDrawElements = None
    glDepthFunc = None
    glEnable = None
    glEnableVertexAttribArray = glFinish = None
    glFramebufferTexture2D = glGenBuffers = None
    glGenFramebuffers = glGenTextures = None
    glGenVertexArrays = glGetAttribLocation = None
    glGetUniformLocation = glLinkProgram = None
    glReadPixels = glTexImage2D = glTexParameteri = None
    glUniform1f = glUniform1i = glUniform2f = None
    glUniformMatrix4fv = None
    glUseProgram = glViewport = None
    shaders = None
from PIL import Image

from modules.renderer.src.taxonomy_renderer_gl_vo import shader_uniform_locations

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

# ── GPU blend shaders for overlay / color_burn ─────────────────────────────
# These replace the CPU readback → composite → re-upload round-trip.
# The vertex shader is the main pipeline's VERTEX_SHADER (from
# taxonomy_renderer_constant), so the layer quad is positioned with the same
# model/view/projection transform as the normal draw path.  The fragment
# shader samples the base (accumulated frame) at screen space and the layer
# at the layer-space UV, applies the W3C source-over blend formula, and
# writes the result to the destination FBO.
#
# Uniforms:
#   base_texture   – sampler2D, the current accumulated frame (TEXTURE0)
#   source_texture – sampler2D, the layer's texture (TEXTURE1)
#   canvas_size    – vec2, the render target size in pixels
#
# Inputs (from VERTEX_SHADER):
#   uv       – vec2, layer-space UV (1.0 - in_uv.y flips so the texture is
#              right-side up, matching the main pipeline)
#   world_xy – vec2, world-space position (unused here)
#
# The base texture is sampled at gl_FragCoord.xy / canvas_size.  Both
# gl_FragCoord and the FBO texture storage use GL bottom-up convention, so
# no Y flip is needed for the base.

BLEND_VERTEX_SHADER = """
#version 330
in vec3 in_position;
in vec2 in_uv;
uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
out vec2 uv;
out vec2 world_xy;
void main() {
    uv = vec2(in_uv.x, 1.0 - in_uv.y);
    world_xy = (model * vec4(in_position, 1.0)).xy;
    gl_Position = projection * view * model * vec4(in_position, 1.0);
}
"""

OVERLAY_FRAGMENT_SHADER = """
#version 330
uniform sampler2D base_texture;
uniform sampler2D source_texture;
uniform vec2 canvas_size;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    vec4 layer = texture(source_texture, uv);
    vec2 screen_uv = gl_FragCoord.xy / canvas_size;
    vec4 base = texture(base_texture, screen_uv);
    if (layer.a <= 0.0) {
        frag_color = base;
        return;
    }
    vec3 b = base.rgb;
    vec3 l = layer.rgb;
    vec3 blended = mix(2.0 * b * l, 1.0 - 2.0 * (1.0 - b) * (1.0 - l), step(0.5, b));
    float base_a = base.a;
    float src_a = layer.a;
    float out_a = base_a + src_a * (1.0 - base_a);
    float delta = max(out_a, 1e-6);
    // W3C non-normal blend with straight alpha (matches blend_nonnormal)
    vec3 blend_eff = l * (1.0 - base_a) + base_a * blended;
    vec3 out_rgb = (b * base_a * (1.0 - src_a) + src_a * blend_eff) / delta;
    frag_color = vec4(out_rgb, out_a);
}
"""

COLOR_BURN_FRAGMENT_SHADER = """
#version 330
uniform sampler2D base_texture;
uniform sampler2D source_texture;
uniform vec2 canvas_size;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    vec4 layer = texture(source_texture, uv);
    vec2 screen_uv = gl_FragCoord.xy / canvas_size;
    vec4 base = texture(base_texture, screen_uv);
    if (layer.a <= 0.0) {
        frag_color = base;
        return;
    }
    vec3 b = base.rgb;
    vec3 l = layer.rgb;
    const float eps = 1e-5;
    vec3 ratio = (1.0 - b) / (l + eps);
    vec3 blended = clamp(1.0 - min(ratio, vec3(1.0)), 0.0, 1.0);
    blended = mix(blended, b, step(vec3(1.0 - eps), l));
    float base_a = base.a;
    float src_a = layer.a;
    float out_a = base_a + src_a * (1.0 - base_a);
    float delta = max(out_a, 1e-6);
    vec3 blend_eff = l * (1.0 - base_a) + base_a * blended;
    vec3 out_rgb = (b * base_a * (1.0 - src_a) + src_a * blend_eff) / delta;
    frag_color = vec4(out_rgb, out_a);
}
"""

MULTIPLY_FRAGMENT_SHADER = """
#version 330
uniform sampler2D base_texture;
uniform sampler2D source_texture;
uniform vec2 canvas_size;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    vec4 layer = texture(source_texture, uv);
    vec2 screen_uv = gl_FragCoord.xy / canvas_size;
    vec4 base = texture(base_texture, screen_uv);
    if (layer.a <= 0.0) {
        frag_color = base;
        return;
    }
    vec3 b = base.rgb;
    vec3 l = layer.rgb;
    vec3 blended = b * l;
    float base_a = base.a;
    float src_a = layer.a;
    float out_a = base_a + src_a * (1.0 - base_a);
    float delta = max(out_a, 1e-6);
    vec3 blend_eff = l * (1.0 - base_a) + base_a * blended;
    vec3 out_rgb = (b * base_a * (1.0 - src_a) + src_a * blend_eff) / delta;
    frag_color = vec4(out_rgb, out_a);
}
"""

SCREEN_FRAGMENT_SHADER = """
#version 330
uniform sampler2D base_texture;
uniform sampler2D source_texture;
uniform vec2 canvas_size;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    vec4 layer = texture(source_texture, uv);
    vec2 screen_uv = gl_FragCoord.xy / canvas_size;
    vec4 base = texture(base_texture, screen_uv);
    if (layer.a <= 0.0) {
        frag_color = base;
        return;
    }
    vec3 b = base.rgb;
    vec3 l = layer.rgb;
    vec3 blended = 1.0 - (1.0 - b) * (1.0 - l);
    float base_a = base.a;
    float src_a = layer.a;
    float out_a = base_a + src_a * (1.0 - base_a);
    float delta = max(out_a, 1e-6);
    vec3 blend_eff = l * (1.0 - base_a) + base_a * blended;
    vec3 out_rgb = (b * base_a * (1.0 - src_a) + src_a * blend_eff) / delta;
    frag_color = vec4(out_rgb, out_a);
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
        locs = shader_uniform_locations(accum_prog)
        glUniform1i(locs["accum_src"], 0)
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, sample_tex)
        glUniform1i(locs["sample"], 1)
        glActiveTexture(GL_TEXTURE0)
        glUniform1f(locs["weight"], weight)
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
        glUniform1i(shader_uniform_locations(resolve_prog)["accum_src"], 0)
        glBindFramebuffer(GL_FRAMEBUFFER, sample_fbo)
        glViewport(0, 0, width, height)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        glFinish()
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    @staticmethod
    def compile_blend_shader(fragment_source: str) -> int:
        """Compile a blend shader program (BLEND_VERTEX_SHADER + fragment)."""
        return RendererFboHelper._compile_program(BLEND_VERTEX_SHADER, fragment_source)

    @staticmethod
    def create_blend_fbo(width: int, height: int) -> tuple[int, int]:
        """Create a single RGBA8 FBO + texture for blend pass ping-pong.

        Returns (fbo_id, tex_id).
        """
        tex = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, tex)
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

        fbo = int(glGenFramebuffers(1))
        glBindFramebuffer(GL_FRAMEBUFFER, fbo)
        glFramebufferTexture2D(
            GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, tex, 0
        )
        glBindFramebuffer(GL_FRAMEBUFFER, 0)

        return (fbo, tex)

    @staticmethod
    def delete_blend_fbo(fbo_id: int, tex_id: int) -> None:
        """Delete a blend FBO and its texture."""
        if glDeleteFramebuffers is None:
            return
        if fbo_id != 0:
            glDeleteFramebuffers(1, [fbo_id])
        if tex_id != 0:
            glDeleteTextures(1, [tex_id])

    @staticmethod
    def blit_fbo(src_fbo: int, dst_fbo: int, width: int, height: int) -> None:
        """Blit the color attachment from src_fbo to dst_fbo.

        Both FBOs must have the same size and RGBA8 format.
        """
        glBindFramebuffer(GL_READ_FRAMEBUFFER, src_fbo)
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER, dst_fbo)
        glBlitFramebuffer(
            0, 0, width, height, 0, 0, width, height, GL_COLOR_BUFFER_BIT, GL_LINEAR
        )
        glBindFramebuffer(GL_FRAMEBUFFER, 0)

    @staticmethod
    def run_blend_shader_pass(
        prog: int,
        vao: int,
        base_tex: int,
        layer_tex: int,
        dest_fbo: int,
        model: np.ndarray,
        view: np.ndarray,
        projection: np.ndarray,
        canvas_size: tuple[int, int],
        width: int,
        height: int,
    ) -> None:
        """Run one blend shader pass: base + layer -> dest_fbo.

        The shader reads:
          - base_texture (TEXTURE0): current accumulated frame
          - source_texture (TEXTURE1): the layer's texture
          - canvas_size (vec2): render target size for screen UV calc

        ``model``/``view``/``projection`` are 4x4 matrices (row-major numpy
        arrays) used to position the layer quad, matching the main pipeline.
        The VAO is the pipeline VAO (layer quad geometry); its attributes are
        already bound so no re-link is needed.
        """
        # Stash the caller's render target: the accum path runs this pass
        # inside a sample/blend FBO and deliberately re-binds it afterwards,
        # while the main pipeline pass draws into the default framebuffer
        # and must leave it bound for the next layer.
        caller_fbo = dest_fbo
        glDisable(GL_BLEND)
        glDisable(GL_DEPTH_TEST)
        glUseProgram(prog)
        glBindVertexArray(vao)

        # Uniform locations come from the shared process-global cache in
        # ``taxonomy_renderer_gl_vo``; the blend-specific keys (base_texture,
        # canvas_size) are part of that cache's key set, so no per-call
        # ``glGetUniformLocation`` round-trips are needed here.
        locs = shader_uniform_locations(prog)
        base_loc = locs["base_texture"]
        src_loc = locs["source_texture"]
        canvas_loc = locs["canvas_size"]
        model_loc = locs["model"]
        view_loc = locs["view"]
        proj_loc = locs["projection"]

        # Bind base texture to TEXTURE0
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, base_tex)
        glUniform1i(base_loc, 0)

        # Bind layer texture to TEXTURE1
        glActiveTexture(GL_TEXTURE1)
        glBindTexture(GL_TEXTURE_2D, layer_tex)
        glUniform1i(src_loc, 1)
        glActiveTexture(GL_TEXTURE0)

        glUniform2f(canvas_loc, float(canvas_size[0]), float(canvas_size[1]))
        glUniformMatrix4fv(model_loc, 1, GL_TRUE, model)
        glUniformMatrix4fv(view_loc, 1, GL_TRUE, view)
        glUniformMatrix4fv(proj_loc, 1, GL_TRUE, projection)

        glBindFramebuffer(GL_FRAMEBUFFER, dest_fbo)
        glViewport(0, 0, width, height)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
        # Restore deterministic draw state so a subsequent pass (the next
        # layer of the same frame, or the next frame's draw) does not
        # inherit disabled blend/depth state from this shader pass.
        glBindFramebuffer(GL_FRAMEBUFFER, caller_fbo)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)


# Module-level aliases so existing call sites keep working unchanged.
create_accum_fbo_pair = RendererFboHelper.create_accum_fbo_pair
run_accum_shader = RendererFboHelper.run_accum_shader
run_resolve_shader = RendererFboHelper.run_resolve_shader
compile_blend_shader = RendererFboHelper.compile_blend_shader
create_blend_fbo = RendererFboHelper.create_blend_fbo
delete_blend_fbo = RendererFboHelper.delete_blend_fbo
blit_fbo = RendererFboHelper.blit_fbo
run_blend_shader_pass = RendererFboHelper.run_blend_shader_pass


__all__ = [
    "ACCUM_FRAGMENT_SHADER",
    "ACCUM_VERTEX_SHADER",
    "BLEND_VERTEX_SHADER",
    "COLOR_BURN_FRAGMENT_SHADER",
    "MULTIPLY_FRAGMENT_SHADER",
    "OVERLAY_FRAGMENT_SHADER",
    "RESOLVE_FRAGMENT_SHADER",
    "SCREEN_FRAGMENT_SHADER",
    "RendererFboHelper",
    "blit_fbo",
    "compile_blend_shader",
    "create_accum_fbo_pair",
    "create_blend_fbo",
    "delete_blend_fbo",
    "run_accum_shader",
    "run_blend_shader_pass",
    "run_resolve_shader",
]
