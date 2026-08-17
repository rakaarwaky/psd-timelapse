"""Headless ModernGL renderer for independent 3D scene layers."""

from pathlib import Path
import numpy as np
from PIL import Image

from modules.shared.src.compositor.taxonomy_scene_camera_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
)


_VERTEX_SHADER = """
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

_FRAGMENT_SHADER = """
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
"""


def _normalize(vector: np.ndarray) -> np.ndarray:
    length = np.linalg.norm(vector)
    if length == 0.0:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def _look_at(camera: CameraState) -> np.ndarray:
    position = np.array([camera.position.x, camera.position.y, camera.position.z], dtype=np.float32)
    target = np.array([camera.target.x, camera.target.y, camera.target.z], dtype=np.float32)
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = _normalize(target - position)
    right = _normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def _perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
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


def _translation(position: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def _scale(scale: tuple[float, float, float]) -> np.ndarray:
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale
    return matrix


def _rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [[1, 0, 0, 0], [0, np.cos(rx), -np.sin(rx), 0], [0, np.sin(rx), np.cos(rx), 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [[np.cos(ry), 0, np.sin(ry), 0], [0, 1, 0, 0], [-np.sin(ry), 0, np.cos(ry), 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [[np.cos(rz), -np.sin(rz), 0, 0], [np.sin(rz), np.cos(rz), 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix


def _load_texture_image(layer: SceneLayer) -> Image.Image:
    image = Image.open(Path(layer.texture_path)).convert("RGBA")
    if layer.mask_texture_path is not None:
        mask = Image.open(Path(layer.mask_texture_path)).convert("L")
        if mask.size != image.size:
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        image.putalpha(Image.fromarray(np.minimum(np.asarray(alpha), np.asarray(mask)).astype(np.uint8)))
    if layer.opacity < 1.0:
        alpha = image.getchannel("A")
        image.putalpha(alpha.point(lambda value: round(value * layer.opacity)))
    return image


class ModernGLSceneRenderer:
    """Render independent textured planes through a real perspective camera."""

    def __init__(self) -> None:
        import moderngl

        self._moderngl = moderngl

    def render(self, scene: SceneFrame) -> Image.Image:
        moderngl = self._moderngl
        width, height = scene.output_size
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
        view = _look_at(scene.camera)
        projection = _perspective(scene.camera, scene.output_size)
        program["view"].write(view.T.tobytes())
        program["projection"].write(projection.T.tobytes())
        if scene.clip_bounds is not None:
            program["clip_bounds"].value = scene.clip_bounds

        for layer in scene.layers:
            if not layer.visible:
                continue
            image = _load_texture_image(layer)
            texture = context.texture(image.size, 4, image.tobytes())
            texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
            texture.use(0)
            width_px, height_px = image.size
            transform = layer.transform
            model = (
                _translation((transform.position.x, transform.position.y, transform.position.z))
                @ _rotation_xyz((transform.rotation.x, transform.rotation.y, transform.rotation.z))
                @ _scale((width_px * transform.scale.x, height_px * transform.scale.y, transform.scale.z))
            )
            program["model"].write(model.T.tobytes())
            program["clip_enabled"].value = int(scene.clip_bounds is not None and layer.kind is not SceneLayerKind.UI)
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


__all__ = ["ModernGLSceneRenderer"]
