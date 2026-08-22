import numpy as np
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import CameraState, SceneLayer


def normalize(vector: np.ndarray) -> np.ndarray:
    length = float(np.linalg.norm(vector))
    if length <= 1e-9:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def look_at(camera: CameraState) -> np.ndarray:
    position = np.array([camera.position.x, camera.position.y, camera.position.z], dtype=np.float32)
    target = np.array([camera.target.x, camera.target.y, camera.target.z], dtype=np.float32)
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


def load_texture_image(layer: SceneLayer) -> Image.Image:
    from pathlib import Path

    image = Image.open(Path(layer.texture_path)).convert("RGBA")
    if layer.mask_texture_path is not None:
        mask = Image.open(Path(layer.mask_texture_path)).convert("L")
        if mask.size != image.size:
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        image.putalpha(Image.fromarray(np.minimum(np.asarray(alpha), np.asarray(mask)).astype(np.uint8)))
    if layer.opacity < 1.0:
        alpha = image.getchannel("A")
        alpha_lut = [round(i * layer.opacity) for i in range(256)]
        image.putalpha(alpha.point(alpha_lut))
    return image


def find_perspective_coeffs(
    src_points: list[tuple[float, float]],
    dst_points: list[tuple[float, float]],
) -> tuple[float, ...]:
    matrix = []
    for (src_x, src_y), (dst_x, dst_y) in zip(src_points, dst_points, strict=False):
        matrix.append([dst_x, dst_y, 1, 0, 0, 0, -src_x * dst_x, -src_x * dst_y])
        matrix.append([0, 0, 0, dst_x, dst_y, 1, -src_y * dst_x, -src_y * dst_y])
    a_mat = np.array(matrix, dtype=np.float64)
    b_vec = np.array([coord for pt in src_points for coord in pt], dtype=np.float64)
    res = np.linalg.lstsq(a_mat, b_vec, rcond=None)[0]
    return tuple(float(x) for x in res)


def render_scene_software(scene_frame: object) -> Image.Image:
    from modules.shared.src.compositor.taxonomy_compositor_vo import SceneFrame

    if not isinstance(scene_frame, SceneFrame):
        raise TypeError("scene_frame must be an instance of SceneFrame")

    width, height = scene_frame.output_size
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))

    view = look_at(scene_frame.camera)
    projection = perspective(scene_frame.camera, scene_frame.output_size)

    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        image = load_texture_image(layer)
        width_px, height_px = image.size
        transform = layer.transform
        model = (
            translation(
                (
                    transform.position.x,
                    transform.position.y,
                    transform.position.z,
                )
            )
            @ rotation_xyz(
                (
                    transform.rotation.x,
                    transform.rotation.y,
                    transform.rotation.z,
                )
            )
            @ scale(
                (
                    width_px * transform.scale.x,
                    height_px * transform.scale.y,
                    transform.scale.z,
                )
            )
        )
        mvp = projection @ view @ model

        corners_local = [
            np.array([-0.5, 0.5, 0.0, 1.0], dtype=np.float32),
            np.array([-0.5, -0.5, 0.0, 1.0], dtype=np.float32),
            np.array([0.5, -0.5, 0.0, 1.0], dtype=np.float32),
            np.array([0.5, 0.5, 0.0, 1.0], dtype=np.float32),
        ]
        src_points = [
            (0.0, 0.0),
            (0.0, float(height_px)),
            (float(width_px), float(height_px)),
            (float(width_px), 0.0),
        ]
        dst_points = []
        for c in corners_local:
            clip_p = mvp @ c
            w_clip = clip_p[3] if abs(clip_p[3]) > 1e-6 else 1e-6
            ndc_x = clip_p[0] / w_clip
            ndc_y = clip_p[1] / w_clip
            screen_x = (ndc_x + 1.0) * 0.5 * width
            screen_y = (1.0 - ndc_y) * 0.5 * height
            dst_points.append((float(screen_x), float(screen_y)))

        try:
            coeffs = find_perspective_coeffs(src_points, dst_points)
            warped = image.transform(
                (width, height),
                Image.Transform.PERSPECTIVE,
                coeffs,
                Image.Resampling.BILINEAR,
            )
            canvas.alpha_composite(warped)
        except (np.linalg.LinAlgError, OSError, TypeError, ValueError, ZeroDivisionError):
            continue

    return canvas

