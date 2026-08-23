"""GPU-accelerated offscreen 2.5D plane rasterization via EGL and OpenGL."""

from typing import Any

import numpy as np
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
    if layer.texture_path:
        import os
        if os.path.exists(layer.texture_path):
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

