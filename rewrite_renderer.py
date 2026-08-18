import re

with open("modules/compositor/src/capabilities_technical_rendering.py", "r") as f:
    content = f.read()

header = """import asyncio
import os
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from PIL import Image

from modules.compositor.src.utility_technical_rendering import (
    load_texture_image,
    look_at,
    perspective,
    rotation_xyz,
    scale,
    translation,
)
from modules.shared.src.common.contract_adapter_protocol import VideoPort
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameBufferVO,
    FrameRate,
    QualityPreset,
    Resolution,
    ToggleVO,
    VideoWriterVO,
)
from modules.shared.src.compositor.contract_technical_rendering_protocol import (
    TechnicalRenderingProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS
from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    SceneFrame,
    SceneLayerKind,
)

_VERTEX_SHADER = \"\"\"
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
\"\"\"

_FRAGMENT_SHADER = \"\"\"
#version 330
uniform sampler2D source_texture;
uniform int clip_enabled;
uniform vec4 clip_bounds;
in vec2 uv;
in vec2 world_xy;
out vec4 frag_color;
void main() {
    if (clip_enabled == 1 && (world_xy.x < clip_bounds.x || world_xy.x > clip_bounds.z || world_xy.y < clip_bounds.y || world_xy.y > clip_bounds.w)) {
        discard;
    }
    frag_color = texture(source_texture, uv);
}
\"\"\"


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesTechnicalRendering(TechnicalRenderingProtocol):
    \"\"\"Render independent textured planes through a real perspective camera.\"\"\"

    def __init__(self) -> None:
        import moderngl

        self._moderngl = moderngl

    # ─── Block 2: Public Contract (domain protocol ONLY) ──
    def render(self, scene_frame: SceneFrame, work_dir: Path | None = None) -> Image.Image:
        moderngl = self._moderngl
        width, height = scene_frame.output_size
        context = moderngl.create_standalone_context(require=330)
        color = context.texture((width, height), 4)
        depth = context.depth_renderbuffer((width, height))
        framebuffer = context.framebuffer(color_attachments=[color], depth_attachment=depth)
        framebuffer.use()
        context.viewport = (0, 0, width, height)
        context.enable(moderngl.BLEND | moderngl.DEPTH_TEST)
        context.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        framebuffer.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        program = context.program(vertex_shader=_VERTEX_SHADER, fragment_shader=_FRAGMENT_SHADER)
        vertices = np.array(
            [
                -0.5, -0.5, 0.0, 0.0, 0.0,
                 0.5, -0.5, 0.0, 1.0, 0.0,
                 0.5,  0.5, 0.0, 1.0, 1.0,
                -0.5,  0.5, 0.0, 0.0, 1.0,
            ], dtype="f4"
        )
        indices = np.array([0, 1, 2, 0, 2, 3], dtype="i4")
        vertex_buffer = context.buffer(vertices.tobytes())
        index_buffer = context.buffer(indices.tobytes())
        vertex_array = context.vertex_array(program, [(vertex_buffer, "3f 2f", "in_position", "in_uv")], index_buffer)
        view = look_at(scene_frame.camera)
        projection = perspective(scene_frame.camera, scene_frame.output_size)
        program["view"].write(view.T.tobytes())
        program["projection"].write(projection.T.tobytes())
        if scene_frame.clip_bounds is not None:
            program["clip_bounds"].value = scene_frame.clip_bounds

        for layer in scene_frame.layers:
            if not layer.visible:
                continue
            image = load_texture_image(layer)
            texture = context.texture(image.size, 4, image.tobytes())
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
            program["clip_enabled"].value = int(scene_frame.clip_bounds is not None and layer.kind is SceneLayerKind.DESIGN)
            program["source_texture"].value = 0
            vertex_array.render(moderngl.TRIANGLES)
            texture.release()

        pixels = framebuffer.read(components=4, alignment=1)
        image = Image.frombytes("RGBA", (width, height), pixels)
        image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        vertex_array.release()
        index_buffer.release()
        vertex_buffer.release()
        program.release()
        framebuffer.release()
        depth.release()
        color.release()
        context.release()
        return image

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────
    def __repr__(self) -> str:
        return "CapabilitiesTechnicalRendering()"
"""

# Extract the bottom part of the file starting from `@dataclass(frozen=True)\nclass EncodingConfig:`
import re
bottom_match = re.search(r'(@dataclass\(frozen=True\)\nclass EncodingConfig:.*)', content, re.DOTALL)
bottom = bottom_match.group(1)

# Modify the __all__ at the end of the file
bottom = bottom.replace('"ModernGLSceneRenderer"', '"CapabilitiesTechnicalRendering"')

new_content = header + "\n\n" + bottom

with open("modules/compositor/src/capabilities_technical_rendering.py", "w") as f:
    f.write(new_content)
