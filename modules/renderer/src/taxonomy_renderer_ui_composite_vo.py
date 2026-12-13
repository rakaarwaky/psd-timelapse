"""GPU draw pass for a UI rows-strip composite quad.

Extracted from ``utility_gpu_rasterizer`` to keep that file under the
AES301 size budget.  ``draw_ui_composite`` uploads a layer's UI rows strip
as a small transient texture and draws it as a quad offset within the
shell's texture space, replacing the per-frame CPU
``shell.copy() + alpha_composite(rows)`` step.  It is stateless: every
GL handle it needs (the layer, uniform locations, the delete list, and
canvas size) is passed in, so no pipeline state lives here.

The home is taxonomy for the same AES201 reason as the other GPU helpers:
a utility may not import a sibling utility, so the rasterizer's UI-composite
draw pass lives here and the rasterizer (a utility) imports it.  The
``RendererUiCompositeHelper`` class carries the draw pass, mirroring the
other GPU helper namespaces.
"""

from __future__ import annotations

from typing import Any

from modules.compositor.src.taxonomy_compositor_scene_vo import SceneLayer

# On headless CI runners (no GPU, no display) PyOpenGL's platform probe
# raises AttributeError at import time.  Stub out every symbol so the
# draw pass degrades to no-ops; the container layer already checks
# None callables and falls back to the Pillow software rasterizer.
try:
    from OpenGL.GL import (
        GL_LINEAR,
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
        glActiveTexture,
        glBindTexture,
        glDrawElements,
        glGenTextures,
        glTexImage2D,
        glTexParameteri,
        glUniform1i,
        glUniformMatrix4fv,
    )
    _gl_import_ok = True
except (ImportError, AttributeError):
    _gl_import_ok = False
    GL_LINEAR = None
    GL_RGBA = None
    GL_SRC_ALPHA = None
    GL_TEXTURE0 = None
    GL_TEXTURE_2D = None
    GL_TEXTURE_MAG_FILTER = None
    GL_TEXTURE_MIN_FILTER = None
    GL_TRIANGLES = None
    GL_TRUE = None
    GL_UNSIGNED_BYTE = None
    GL_UNSIGNED_INT = None
    glActiveTexture = None
    glBindTexture = None
    glDrawElements = None
    glGenTextures = None
    glTexImage2D = None
    glTexParameteri = None
    glUniform1i = None
    glUniformMatrix4fv = None

from modules.renderer.src.taxonomy_renderer_vo import layer_model_matrix


class RendererUiCompositeHelper:
    """Stateless draw pass for a layer's UI rows-strip composite quad."""

    @staticmethod
    def draw_ui_composite(
        layer: SceneLayer,
        locations: dict[str, Any],
        textures_to_delete: list[int],
        width: int,
        height: int,
    ) -> None:
        """Draw the UI rows strip as a small quad at its offset within the shell.

        When ``layer.ui_composite`` is set, the second element is the rows
        image and the first element's offset is the top-left pixel position
        within the shell texture's local space.  The rows strip is uploaded
        as a small texture and drawn as a quad at the computed world-space
        position.  The shell's model matrix is already set on the GPU, so
        the rows strip uses a model matrix that offsets it to the correct
        position within the shell plane.
        """
        composite = layer.ui_composite
        if composite is None:
            return
        rows_image, (offset_x, offset_y) = composite
        if rows_image is None or (
            offset_x == 0 and offset_y == 0 and rows_image.width == 0
        ):
            return
        # Upload the rows strip as a small transient texture.
        rows_tex_id = int(glGenTextures(1))
        glBindTexture(GL_TEXTURE_2D, rows_tex_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGBA,
            rows_image.width,
            rows_image.height,
            0,
            GL_RGBA,
            GL_UNSIGNED_BYTE,
            rows_image.tobytes(),
        )
        # The shell texture is output_size, so the offset in world units is
        # derived from the shell's model matrix.  The shell quad is centered at
        # transform.position and spans [-0.5*shell_w*scale_x, +0.5*shell_w*scale_x]
        # in world X and [-0.5*shell_h*scale_y, +0.5*shell_h*scale_y] in world Y
        # (world Y points UP).  The offset is given in PIL coordinates (y=0 at
        # TOP, increasing downward), so we must convert:
        #   world_y = +0.5 * shell_h * scale_y - offset_y * scale_y
        # The layer_model_matrix centers the rows strip quad at its position,
        # so we set the center to the top-left corner of the rows strip plus
        # half the strip's height.
        transform = layer.transform
        shell_w = width   # shell texture width (output_size[0])
        shell_h = height  # shell texture height (output_size[1])
        scale_x = transform.scale.x
        scale_y = transform.scale.y
        # World-space top of shell: +0.5 * shell_h * scale_y
        shell_top_world_y = transform.position.y + 0.5 * shell_h * scale_y
        # Rows strip top in world space (PIL y increases downward)
        rows_top_world_y = shell_top_world_y - offset_y * scale_y
        # layer_model_matrix centers the quad; moving from the strip top down
        # to its center DECREASES world Y (Y points up).
        rows_strip_center_y = rows_top_world_y - 0.5 * rows_image.height * scale_y
        wx = transform.position.x + offset_x * scale_x
        wy = rows_strip_center_y
        model = layer_model_matrix(layer, rows_image.width, rows_image.height)
        # Adjust the translation to position the rows strip at the offset.
        model[0, 3] += wx
        model[1, 3] += wy

        # Bind the rows texture and draw.
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, rows_tex_id)
        glUniform1i(locations["source_texture"], 0)
        glUniformMatrix4fv(locations["model"], 1, GL_TRUE, model)
        glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)

        # Restore the shell's model matrix for the next layer.
        shell_model = layer_model_matrix(layer, shell_w, shell_h)
        glUniformMatrix4fv(locations["model"], 1, GL_TRUE, shell_model)

        # The rows texture is transient; add it to the delete list.
        textures_to_delete.append(rows_tex_id)


draw_ui_composite = RendererUiCompositeHelper.draw_ui_composite

__all__ = [
    "RendererUiCompositeHelper",
    "draw_ui_composite",
]
