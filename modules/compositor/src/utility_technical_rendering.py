import subprocess  # nosec B404 — argument-list FFmpeg probe, no shell
from collections import OrderedDict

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


_TEXTURE_STORE_LIMIT = 512
_texture_store: OrderedDict[str, Image.Image] = OrderedDict()


def store_texture(path_str: str, image: Image.Image) -> None:
    """Register one rendered frame texture under its virtual path."""
    _texture_store[path_str] = image
    _texture_store.move_to_end(path_str)
    while len(_texture_store) > _TEXTURE_STORE_LIMIT:
        _texture_store.popitem(last=False)


def peek_texture(path_str: str) -> Image.Image | None:
    """Return a stored texture copy, or None when absent."""
    image = _texture_store.get(path_str)
    if image is not None:
        _texture_store.move_to_end(path_str)
        return image.copy()
    return None


def load_texture_image(layer: SceneLayer) -> Image.Image:
    if getattr(layer, "image_data", None) is not None and isinstance(layer.image_data, Image.Image):
        image = layer.image_data.convert("RGBA") if layer.image_data.mode != "RGBA" else layer.image_data.copy()
    elif layer.texture_path in _texture_store:
        image = _texture_store[layer.texture_path].copy()
        _texture_store.move_to_end(layer.texture_path)
    else:
        from pathlib import Path

        loaded = Image.open(Path(layer.texture_path)).convert("RGBA")
        store_texture(layer.texture_path, loaded)
        image = loaded.copy()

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

        xs = [p[0] for p in dst_points]
        ys = [p[1] for p in dst_points]
        min_x = max(0, int(np.floor(min(xs))))
        min_y = max(0, int(np.floor(min(ys))))
        max_x = min(width, int(np.ceil(max(xs))))
        max_y = min(height, int(np.ceil(max(ys))))

        if min_x >= max_x or min_y >= max_y:
            continue

        box_w = max_x - min_x
        box_h = max_y - min_y
        dst_points_box = [(p[0] - min_x, p[1] - min_y) for p in dst_points]

        try:
            coeffs = find_perspective_coeffs(src_points, dst_points_box)
            warped = image.transform(
                (box_w, box_h),
                Image.Transform.PERSPECTIVE,
                coeffs,
                Image.Resampling.BILINEAR,
            )
            canvas.alpha_composite(warped, dest=(min_x, min_y))
        except (np.linalg.LinAlgError, OSError, TypeError, ValueError, ZeroDivisionError):
            continue

    return canvas




def normalize_video_size(size: tuple[int, int] | object) -> tuple[int, int]:
    """Normalize a size given as tuple, attribute pair, or nested dimensions."""
    if isinstance(size, tuple) and len(size) == 2:
        return int(size[0]), int(size[1])

    width = getattr(size, "width", None)
    height = getattr(size, "height", None)
    if width is not None and height is not None:
        return int(width), int(height)

    dimensions = getattr(size, "dimensions", None)
    if dimensions is not None:
        d_width = getattr(dimensions, "width", None)
        d_height = getattr(dimensions, "height", None)
        if d_width is not None and d_height is not None:
            return int(d_width), int(d_height)

    raise TypeError(f"Unsupported size type for video recording: {type(size)!r}")


def resolve_video_codec(ffmpeg_path: str, preferred: str) -> str:
    """Resolve the active H.264 encoder supported by local FFmpeg."""
    if preferred != "libx264":
        return preferred
    try:
        # ffmpeg_path comes from trusted local config; argument list form
        proc = subprocess.run(  # nosec B603
            [ffmpeg_path, "-encoders"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return preferred
    if "libx264" in proc.stdout:
        return "libx264"
    if "libopenh264" in proc.stdout:
        return "libopenh264"
    if "h264_nvenc" in proc.stdout:
        return "h264_nvenc"
    return preferred
