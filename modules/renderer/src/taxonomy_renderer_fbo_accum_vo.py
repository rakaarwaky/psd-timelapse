"""GPU FBO motion-blur accumulation state and lifecycle (RENDER-13 option 1).

Phase 1: each shutter sample is drawn into a uint8 sample FBO, then
gamma-decoded into a float32 ping-pong accumulator with its normalized
shutter weight. Phase 2: a resolve shader gamma-encodes back to sRGB.
One ``glReadPixels`` replaces N CPU readbacks.

Extracted from ``utility_gpu_rasterizer`` to keep that file under the
AES301 line-count ratchet. The process-global FBO state (ids, active flag)
lives in a plain dict (``FboAccumState`` alias) owned by the rasterizer;
this module provides the pure functions that operate on that state.

The FBO shader programs and the ``run_accum_shader`` /
``run_resolve_shader`` runners stay in
``modules.renderer.src.taxonomy_renderer_fbo_vo``; this module owns only the
renderer-side state class and the per-frame draw loop.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import Any, Final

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
        GL_BLEND,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_FRAMEBUFFER,
        GL_LEQUAL,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_RGBA,
        GL_SRC_ALPHA,
        GL_TEXTURE0,
        GL_TRUE,
        GL_UNSIGNED_BYTE,
        glActiveTexture,
        glBindFramebuffer,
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
        glEnable,
        glFinish,
        glReadPixels,
        glUniform1i,
        glUniformMatrix4fv,
        glUseProgram,
        glViewport,
    )
    _fbo_accum_gl_import_ok = True
except (ImportError, AttributeError):
    _fbo_accum_gl_import_ok = False
    # Stub out every symbol so downstream code can reference them without
    # NameError; the container layer checks _fbo_accum_gl_import_ok / None
    # callables and degrades to the CPU software rasterizer.
    _GLError = type("_GLError", (Exception,), {})
    GL_BLEND = GL_COLOR_BUFFER_BIT = None
    GL_DEPTH_TEST = None
    GL_FRAMEBUFFER = None
    GL_LEQUAL = None
    GL_ONE_MINUS_SRC_ALPHA = None
    GL_RGBA = GL_SRC_ALPHA = None
    GL_TEXTURE0 = None
    GL_TRUE = GL_UNSIGNED_BYTE = None
    glActiveTexture = None
    glBindFramebuffer = glBindVertexArray = None
    glBlendFunc = glClear = None
    glClearColor = glDeleteBuffers = None
    glDeleteFramebuffers = glDeleteProgram = None
    glDeleteTextures = glDeleteVertexArrays = None
    glDepthFunc = glEnable = None
    glFinish = glReadPixels = None
    glUniform1i = glUniformMatrix4fv = None
    glUseProgram = glViewport = None
from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.renderer.src.taxonomy_renderer_blend_vo import (
    _CPU_FALLBACK_MODES,
    _delete_textures,
    _set_layer_blend_state,
)
from modules.renderer.src.taxonomy_renderer_fbo_vo import (
    COLOR_BURN_FRAGMENT_SHADER,
    MULTIPLY_FRAGMENT_SHADER,
    OVERLAY_FRAGMENT_SHADER,
    SCREEN_FRAGMENT_SHADER,
    blit_fbo,
    compile_blend_shader,
    create_accum_fbo_pair,
    create_blend_fbo,
    delete_blend_fbo,
    run_accum_shader,
    run_blend_shader_pass,
    run_resolve_shader,
)
from modules.renderer.src.taxonomy_renderer_gl_vo import (
    _draw_scene_layer,
    shader_uniform_locations,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    SurfaceImageResolver,
    layer_model_matrix,
    look_at,
    perspective,
)


class RendererFboAccumHelper:
    """Namespace class for the FBO motion-blur accumulation state and lifecycle."""

    # ── Process-global FBO accumulation state ─────────────────────
    # AES404-exception (RENDER-06): process-global EGL/GL state.
    # The state is a plain dict (not a dataclass) so the utility file stays
    # class-free; the rasterizer owns the instance and passes it by reference.
    _ACCUM_FBO_SIZE: Final = 2

    _FBO_STATE_KEYS: Final = (
        "fbo_ids",
        "tex_ids",
        "sample_fbo_id",
        "sample_tex_id",
        "accum_program",
        "resolve_program",
        "vao",
        "vbo",
        "ebo",
        "active",
        "overlay_blend_program",
        "color_burn_blend_program",
        "blend_base_fbo",
        "blend_base_tex",
    )


    @staticmethod
    def _new_fbo_accum_state() -> dict[str, Any]:
        """Return a fresh FBO accumulation state dict."""
        return {
            "fbo_ids": [],
            "tex_ids": [],
            "sample_fbo_id": 0,
            "sample_tex_id": 0,
            "accum_program": 0,
            "resolve_program": 0,
            "vao": 0,
            "vbo": 0,
            "ebo": 0,
            "active": False,
            "overlay_blend_program": 0,
            "color_burn_blend_program": 0,
            "blend_base_fbo": 0,
            "blend_base_tex": 0,
        }


    # Backwards-compatible alias: existing code references ``FboAccumState()``
    # as a constructor. This callable returns the dict-shaped state.
    FboAccumState = _new_fbo_accum_state
    @staticmethod
    def _delete_gl_resource(handle: int | None, deleter: Any) -> None:
        """Safely call a GL deleter with the correct signature.

        Texture ids are batched through ``_delete_textures`` (the shared helper
        in ``utility_gpu_blend``); all other handles use their own deleter.
        """
        if handle is None:
            return
        if deleter is glDeleteTextures:
            _delete_textures([handle])
            return
        try:
            if deleter is glDeleteProgram:
                deleter(handle)
            else:
                deleter(1, [handle])
        except (RuntimeError, OSError, TypeError, ValueError, _GLError):
            pass


    @staticmethod
    def accum_fbo_init(state: dict[str, Any], width: int, height: int) -> None:
        """Create float32 accum FBOs, uint8 sample FBO, and both shader programs."""
        if state["active"]:
            return
        (
            state["fbo_ids"],
            state["tex_ids"],
            state["sample_fbo_id"],
            state["sample_tex_id"],
            state["accum_program"],
            state["resolve_program"],
            state["vao"],
            state["vbo"],
            state["ebo"],
        ) = create_accum_fbo_pair(width, height)
        state["active"] = True


    @staticmethod
    def accum_fbo_release(state: dict[str, Any]) -> None:
        """Destroy all FBO accumulation resources."""
        if not state["active"]:
            return
        for fbo in state["fbo_ids"]:
            RendererFboAccumHelper._delete_gl_resource(fbo, glDeleteFramebuffers)
        for tex in state["tex_ids"]:
            RendererFboAccumHelper._delete_gl_resource(tex, glDeleteTextures)
        RendererFboAccumHelper._delete_gl_resource(state["sample_fbo_id"], glDeleteFramebuffers)
        RendererFboAccumHelper._delete_gl_resource(state["sample_tex_id"], glDeleteTextures)
        RendererFboAccumHelper._delete_gl_resource(state["vao"], glDeleteVertexArrays)
        RendererFboAccumHelper._delete_gl_resource(state["vbo"], glDeleteBuffers)
        RendererFboAccumHelper._delete_gl_resource(state["ebo"], glDeleteBuffers)
        RendererFboAccumHelper._delete_gl_resource(state["accum_program"], glDeleteProgram)
        RendererFboAccumHelper._delete_gl_resource(state["resolve_program"], glDeleteProgram)
        if state["overlay_blend_program"]:
            RendererFboAccumHelper._delete_gl_resource(state["overlay_blend_program"], glDeleteProgram)
        if state["color_burn_blend_program"]:
            RendererFboAccumHelper._delete_gl_resource(state["color_burn_blend_program"], glDeleteProgram)
        delete_blend_fbo(state["blend_base_fbo"], state["blend_base_tex"])
        state["fbo_ids"] = []
        state["tex_ids"] = []
        state["sample_fbo_id"] = 0
        state["sample_tex_id"] = 0
        state["accum_program"] = 0
        state["resolve_program"] = 0
        state["vao"] = 0
        state["vbo"] = 0
        state["ebo"] = 0
        state["overlay_blend_program"] = 0
        state["color_burn_blend_program"] = 0
        state["blend_base_fbo"] = 0
        state["blend_base_tex"] = 0
        state["active"] = False


    @staticmethod
    def _ensure_blend_resources(
        state: dict[str, Any], width: int, height: int
    ) -> None:
        """Lazy-init the blend shader programs and the base FBO for FX layers."""
        if state["overlay_blend_program"] == 0:
            state["overlay_blend_program"] = compile_blend_shader(
                OVERLAY_FRAGMENT_SHADER
            )
        if state["color_burn_blend_program"] == 0:
            state["color_burn_blend_program"] = compile_blend_shader(
                COLOR_BURN_FRAGMENT_SHADER
            )
        if state.get("multiply_blend_program", 0) == 0:
            state["multiply_blend_program"] = compile_blend_shader(
                MULTIPLY_FRAGMENT_SHADER
            )
        if state.get("screen_blend_program", 0) == 0:
            state["screen_blend_program"] = compile_blend_shader(
                SCREEN_FRAGMENT_SHADER
            )
        if state["blend_base_fbo"] == 0:
            state["blend_base_fbo"], state["blend_base_tex"] = create_blend_fbo(
                width, height
            )


    @staticmethod
    def accum_draw_scene_to_fbo(
        state: dict[str, Any],
        scene_frame: SceneFrame,
        locations: dict[str, Any],
        textures_to_delete: list[int],
        width: int,
        height: int,
        pipeline: Any,
        bind_layer_texture: Any,
        resolve_fn: Any = None,
    ) -> None:
        """Render one SceneFrame into the uint8 sample FBO."""
        glBindFramebuffer(GL_FRAMEBUFFER, state["sample_fbo_id"])
        glViewport(0, 0, width, height)
        glClearColor(0.0, 0.0, 0.0, 0.0)
        glClear(GL_COLOR_BUFFER_BIT)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_DEPTH_TEST)
        glDepthFunc(GL_LEQUAL)
        glUseProgram(pipeline.program)
        glBindVertexArray(pipeline.vao)
        view = look_at(scene_frame.camera)
        projection = perspective(scene_frame.camera, (width, height))
        for layer in scene_frame.layers:
            if not layer.visible:
                continue
            _tex_id, texture_size = bind_layer_texture(layer, textures_to_delete)

            if layer.blend_mode in _CPU_FALLBACK_MODES:
                # GPU-native blend pass for overlay / color_burn
                RendererFboAccumHelper._ensure_blend_resources(state, width, height)
                # Copy current sample FBO (base) to blend base FBO
                blit_fbo(
                    state["sample_fbo_id"],
                    state["blend_base_fbo"],
                    width,
                    height,
                )
                # Pick the right blend program
                _BLEND_PROG_MAP = {
                    "overlay": "overlay_blend_program",
                    "color_burn": "color_burn_blend_program",
                    "multiply": "multiply_blend_program",
                    "screen": "screen_blend_program",
                }
                blend_prog = state[_BLEND_PROG_MAP[layer.blend_mode]]
                model = layer_model_matrix(
                    layer, texture_size[0], texture_size[1]
                )
                # Run blend shader: base (blend_base) + layer -> sample_fbo
                run_blend_shader_pass(
                    blend_prog,
                    pipeline.vao,
                    state["blend_base_tex"],
                    _tex_id,
                    state["sample_fbo_id"],
                    model,
                    view,
                    projection,
                    (width, height),
                    width,
                    height,
                )
                # Restore main pipeline state so subsequent layers draw correctly
                glUseProgram(pipeline.program)
                glBindVertexArray(pipeline.vao)
                glActiveTexture(GL_TEXTURE0)
                glUniform1i(locations["source_texture"], 0)
                glUniformMatrix4fv(locations["view"], 1, GL_TRUE, view)
                glUniformMatrix4fv(locations["projection"], 1, GL_TRUE, projection)
                glEnable(GL_BLEND)
                glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
                glEnable(GL_DEPTH_TEST)
                glDepthFunc(GL_LEQUAL)
                glBindFramebuffer(GL_FRAMEBUFFER, state["sample_fbo_id"])
                glViewport(0, 0, width, height)
            else:
                _set_layer_blend_state(
                    layer,
                    (width, height),
                    textures_to_delete,
                    fbo_id=state["sample_fbo_id"],
                    scene_frame=scene_frame,
                    resolve_fn=resolve_fn,
                )
                _draw_scene_layer(layer, locations, texture_size)


    @staticmethod
    def read_sample_fbo_to_image(
        state: dict[str, Any], width: int, height: int
    ) -> Image.Image:
        """Read back a uint8 sample FBO as a top-to-bottom RGBA image."""
        glFinish()
        glBindFramebuffer(GL_FRAMEBUFFER, state["sample_fbo_id"])
        pixels = glReadPixels(0, 0, width, height, GL_RGBA, GL_UNSIGNED_BYTE)
        if not isinstance(pixels, bytes):
            raise TypeError("glReadPixels did not return raw RGBA pixel data")
        image = Image.frombytes("RGBA", (width, height), pixels)
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


    @staticmethod
    def render_batch_accumulated(
        state: dict[str, Any],
        scene_frames: Sequence[SceneFrame],
        weights: Sequence[float],
        surface_manager: SurfaceImageResolver | None = None,
        pipeline: Any = None,
        bind_layer_texture: Any = None,
        bind_surface_manager: Any = None,
        resolve_fn: Any = None,
    ) -> Image.Image:
        """Draw N shutter samples and accumulate them in a single GPU FBO pass.

        ``pipeline``, ``bind_layer_texture``, ``bind_surface_manager`` and
        ``resolve_fn`` are injected by the rasterizer so the FBO state and the
        pipeline state stay in their respective modules.
        """
        if not scene_frames:
            raise ValueError(
                "render_batch_accumulated requires at least one scene frame"
            )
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

        if bind_surface_manager is not None:
            bind_surface_manager(surface_manager)
        try:
            if pipeline is None or not pipeline.initialized:
                raise RuntimeError(
                    "GPU pipeline not initialized; acquire a render session first"
                )
            if pipeline.size != (width, height):
                raise RuntimeError(
                    f"GPU pipeline size {pipeline.size} does not match frame size "
                    f"{(width, height)}"
                )
            for sf in scene_frames:
                if sf.output_size != (width, height):
                    raise RuntimeError(
                        "render_batch_accumulated: all frames must share the pipeline size"
                    )

            accum_fbo_init(state, width, height)

            program = pipeline.program
            locations = shader_uniform_locations(program)

            glEnable(GL_DEPTH_TEST)
            glDepthFunc(GL_LEQUAL)
            glUseProgram(program)
            glBindVertexArray(pipeline.vao)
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
                accum_draw_scene_to_fbo(
                    state,
                    scene_frames[0],
                    locations,
                    textures_to_delete,
                    width,
                    height,
                    pipeline,
                    bind_layer_texture,
                    resolve_fn,
                )
                glBindFramebuffer(GL_FRAMEBUFFER, state["sample_fbo_id"])
                result = read_sample_fbo_to_image(state, width, height)
            else:
                for fbo in state["fbo_ids"]:
                    glBindFramebuffer(GL_FRAMEBUFFER, fbo)
                    glClearColor(0.0, 0.0, 0.0, 0.0)
                    glClear(GL_COLOR_BUFFER_BIT)
                for i, sf in enumerate(scene_frames):
                    accum_draw_scene_to_fbo(
                        state,
                        sf,
                        locations,
                        textures_to_delete,
                        width,
                        height,
                        pipeline,
                        bind_layer_texture,
                        resolve_fn,
                    )
                    run_accum_shader(
                        state["accum_program"],
                        state["fbo_ids"],
                        state["tex_ids"],
                        state["vao"],
                        i % _ACCUM_FBO_SIZE,
                        (i + 1) % _ACCUM_FBO_SIZE,
                        state["sample_tex_id"],
                        float(weights[i]) * inv_total,
                        width,
                        height,
                    )
                result = run_resolve_shader(
                    state["resolve_program"],
                    state["tex_ids"],
                    state["vao"],
                    n % _ACCUM_FBO_SIZE,
                    state["sample_fbo_id"],
                    width,
                    height,
                )

            if textures_to_delete:
                glDeleteTextures(textures_to_delete)
            return result
        finally:
            # The accum sample/resolve passes leave the FBO bound to the
            # sample FBO; restore the default framebuffer so a subsequent
            # render_frame / render_batch_np draw into it, not the stale
            # sample image (which would composite over it as a ghost).
            glBindFramebuffer(GL_FRAMEBUFFER, 0)
            if bind_surface_manager is not None:
                bind_surface_manager(None)



# Module-level aliases so existing call sites keep working unchanged.
_new_fbo_accum_state = RendererFboAccumHelper._new_fbo_accum_state
_ACCUM_FBO_SIZE = RendererFboAccumHelper._ACCUM_FBO_SIZE
FboAccumState = RendererFboAccumHelper._new_fbo_accum_state
accum_fbo_init = RendererFboAccumHelper.accum_fbo_init
accum_fbo_release = RendererFboAccumHelper.accum_fbo_release
accum_draw_scene_to_fbo = RendererFboAccumHelper.accum_draw_scene_to_fbo
read_sample_fbo_to_image = RendererFboAccumHelper.read_sample_fbo_to_image
render_batch_accumulated = RendererFboAccumHelper.render_batch_accumulated

__all__ = [
    "FboAccumState",
    "RendererFboAccumHelper",
    "accum_draw_scene_to_fbo",
    "accum_fbo_init",
    "accum_fbo_release",
    "read_sample_fbo_to_image",
    "render_batch_accumulated",
]
