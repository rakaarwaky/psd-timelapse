"""GPU interpolated-shutter batch render (lerp between two SceneFrames).

Extracted from ``utility_gpu_rasterizer`` to keep that file under the
AES301 size budget.  ``render_batch_interp`` draws one interpolated shutter
sub-sample without building a new SceneFrame: textures are bound from
*start_frame*; each layer's model matrix is the element-wise lerp of the
two frames' matrices, and the camera is interpolated the same way via the
lerp of the two look_at/perspective products.

The home is taxonomy for the same AES201 reason as the other GPU helpers:
a utility may not import a sibling utility, so the rasterizer's
interpolated-batch entry point lives here.  The draw pass is passed in
collaborators (the pipeline, texture binding, pixel resolution, the blend
FBO, and the readback helper) so no pipeline state lives here — the
rasterizer owns all of it.
"""

from __future__ import annotations

from typing import Any

from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import SceneFrame
from modules.renderer.src.taxonomy_renderer_blend_vo import (
    _CPU_FALLBACK_MODES,
    _set_layer_blend_state,
)
from modules.renderer.src.taxonomy_renderer_fbo_vo import (
    blit_fbo,
    run_blend_shader_pass,
)

_BLEND_PROG_KEYS: dict[str, str] = {
    "overlay": "overlay_prog",
    "color_burn": "color_burn_prog",
    "multiply": "multiply_prog",
    "screen": "screen_prog",
}
from modules.renderer.src.taxonomy_renderer_gl_vo import shader_uniform_locations
from modules.renderer.src.taxonomy_renderer_vo import (
    EglPipelineState,
    SurfaceImageResolver,
    layer_model_matrix,
    lerp_model_matrix,
    look_at,
    perspective,
)

# ── GPU import guard ────────────────────────────────────────────────────────
try:
    from OpenGL.error import Error as _GLError
    from OpenGL.GL import (
        GL_BLEND,
        GL_COLOR_BUFFER_BIT,
        GL_DEPTH_BUFFER_BIT,
        GL_DEPTH_TEST,
        GL_FRAMEBUFFER,
        GL_LEQUAL,
        GL_ONE_MINUS_SRC_ALPHA,
        GL_SRC_ALPHA,
        GL_TEXTURE0,
        GL_TRIANGLES,
        GL_TRUE,
        GL_UNSIGNED_BYTE,
        GL_UNSIGNED_INT,
        glActiveTexture,
        glBindFramebuffer,
        glBindVertexArray,
        glBlendFunc,
        glClear,
        glClearColor,
        glDeleteTextures,
        glDepthFunc,
        glDrawElements,
        glEnable,
        glFinish,
        glReadPixels,
        glUniform1i,
        glUniformMatrix4fv,
        glUseProgram,
        glViewport,
    )
    _gl_import_ok = True
except (ImportError, AttributeError):
    _gl_import_ok = False
    _GLError = type("_GLError", (Exception,), {})
    GL_BLEND = None
    GL_COLOR_BUFFER_BIT = None
    GL_DEPTH_BUFFER_BIT = None
    GL_DEPTH_TEST = None
    GL_FRAMEBUFFER = None
    GL_LEQUAL = None
    GL_ONE_MINUS_SRC_ALPHA = None
    GL_SRC_ALPHA = None
    GL_TEXTURE0 = None
    GL_TRIANGLES = None
    GL_TRUE = None
    GL_UNSIGNED_BYTE = None
    GL_UNSIGNED_INT = None
    glActiveTexture = None
    glBlendFunc = None
    glBindFramebuffer = None
    glBindVertexArray = None
    glClear = None
    glClearColor = None
    glDeleteTextures = None
    glDepthFunc = None
    glDrawElements = None
    glEnable = None
    glFinish = None
    glReadPixels = None
    glUniform1i = None
    glUniformMatrix4fv = None
    glUseProgram = None
    glViewport = None


class GpuInterpBatch:
    """Collaborators the interpolated-batch draw pass needs (injected)."""

    pipeline: EglPipelineState
    bind_pipeline_current: Any
    bind_layer_texture: Any
    resolve_pixels: Any
    blend_fbo: dict[str, Any]
    ensure_blend_fbo: Any
    read_frame_to_numpy: Any
    surface_manager_bind: Any


def render_batch_interp(
    start_frame: SceneFrame,
    end_frame: SceneFrame,
    progress: float,
    ctx: GpuInterpBatch,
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

    pipeline = ctx.pipeline
    blend_fbo = ctx.blend_fbo

    ctx.surface_manager_bind(surface_manager)
    try:
        if not pipeline.initialized:
            raise RuntimeError(
                "GPU pipeline not initialized; acquire a render session first"
            )
        if pipeline.size != (width, height):
            raise RuntimeError(
                f"GPU pipeline size {pipeline.size} does not match frame size "
                f"{(width, height)}"
            )
        if not ctx.bind_pipeline_current():
            raise RuntimeError("Failed to bind EGL context to render thread")

        program = pipeline.program
        vao = pipeline.vao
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
            _tex_id, texture_size = ctx.bind_layer_texture(
                layer, textures_to_delete
            )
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
                ctx.ensure_blend_fbo(width, height)
                blit_fbo(0, blend_fbo["fbo"], width, height)
                blend_prog = blend_fbo[_BLEND_PROG_KEYS[layer.blend_mode]]
                run_blend_shader_pass(
                    blend_prog,
                    pipeline.vao,
                    blend_fbo["tex"],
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
                resolve_fn=ctx.resolve_pixels,
            )
            glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
            glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

        glFinish()
        image_array = ctx.read_frame_to_numpy(width, height)
        image = Image.fromarray(image_array)

        if textures_to_delete:
            glDeleteTextures(textures_to_delete)
        return image
    finally:
        ctx.surface_manager_bind(None)


__all__ = [
    "GpuInterpBatch",
    "render_batch_interp",
]
