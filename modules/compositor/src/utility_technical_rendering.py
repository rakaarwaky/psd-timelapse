"""CPU-side scene rasterization and texture-store utilities."""

from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    TEXTURE_STORE_LIMIT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneFrame,
    SceneLayer,
    look_at,
    lru_lookup,
    lru_store,
    perspective,
    rotation_xyz,
    scale,
    translation,
)

_texture_store: OrderedDict[str, Image.Image] = OrderedDict()


def store_texture(path_str: str, image: Image.Image) -> None:
    """Register one rendered frame texture under its virtual path."""
    lru_store(_texture_store, path_str, image, TEXTURE_STORE_LIMIT)


def peek_texture(path_str: str) -> Image.Image | None:
    """Return a stored texture copy, or None when absent."""
    image = lru_lookup(_texture_store, path_str)
    if image is not None:
        return image.copy()
    return None


def _load_base_layer_image(layer: SceneLayer) -> Image.Image:
    """Resolve the RGBA base image from inline data, cache, or disk."""
    if getattr(layer, "image_data", None) is not None and isinstance(
        layer.image_data, Image.Image
    ):
        if layer.image_data.mode != "RGBA":
            return layer.image_data.convert("RGBA")
        return layer.image_data.copy()
    if (cached := lru_lookup(_texture_store, layer.texture_path)) is not None:
        return cached.copy()
    loaded = Image.open(Path(layer.texture_path)).convert("RGBA")
    store_texture(layer.texture_path, loaded)
    return loaded.copy()


def _apply_mask_and_opacity(image: Image.Image, layer: SceneLayer) -> Image.Image:
    """Composite the layer mask into alpha, then scale alpha by opacity."""
    if layer.mask_texture_path is not None:
        mask = Image.open(Path(layer.mask_texture_path)).convert("L")
        if mask.size != image.size:
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        merged = np.minimum(np.asarray(alpha), np.asarray(mask)).astype(np.uint8)
        image.putalpha(Image.fromarray(merged))
    if layer.opacity < 1.0:
        alpha_lut = [round(i * layer.opacity) for i in range(256)]
        image.putalpha(image.getchannel("A").point(alpha_lut))
    return image


def load_texture_image(layer: SceneLayer) -> Image.Image:
    """Load one layer texture with mask compositing and opacity applied."""
    image = _load_base_layer_image(layer)
    return _apply_mask_and_opacity(image, layer)


def find_perspective_coeffs(
    src_points: list[tuple[float, float]],
    dst_points: list[tuple[float, float]],
) -> tuple[float, ...]:
    """Solve the eight coefficients mapping src points onto dst points."""
    matrix = []
    for (src_x, src_y), (dst_x, dst_y) in zip(src_points, dst_points, strict=False):
        matrix.append([dst_x, dst_y, 1, 0, 0, 0, -src_x * dst_x, -src_x * dst_y])
        matrix.append([0, 0, 0, dst_x, dst_y, 1, -src_y * dst_x, -src_y * dst_y])
    a_mat = np.array(matrix, dtype=np.float64)
    b_vec = np.array([coord for pt in src_points for coord in pt], dtype=np.float64)
    res = np.linalg.lstsq(a_mat, b_vec, rcond=None)[0]
    return tuple(float(x) for x in res)


def _layer_model_matrix(layer: SceneLayer, width_px: int, height_px: int) -> np.ndarray:
    """Build the translation @ rotation @ scale model matrix for one layer."""
    transform = layer.transform
    return (
        translation((transform.position.x, transform.position.y, transform.position.z))
        @ rotation_xyz(
            (transform.rotation.x, transform.rotation.y, transform.rotation.z)
        )
        @ scale(
            (
                width_px * transform.scale.x,
                height_px * transform.scale.y,
                transform.scale.z,
            )
        )
    )


def _layer_bounding_box(
    dst_points: list[tuple[float, float]],
    width: int,
    height: int,
) -> tuple[int, int, int, int] | None:
    """Clip projected corners to the canvas, or None when fully outside."""
    xs = [p[0] for p in dst_points]
    ys = [p[1] for p in dst_points]
    min_x = max(0, int(np.floor(min(xs))))
    min_y = max(0, int(np.floor(min(ys))))
    max_x = min(width, int(np.ceil(max(xs))))
    max_y = min(height, int(np.ceil(max(ys))))
    if min_x >= max_x or min_y >= max_y:
        return None
    return min_x, min_y, max_x, max_y


def _project_layer_corners(
    mvp: np.ndarray,
    width: int,
    height: int,
) -> tuple[list[tuple[float, float]], tuple[int, int, int, int] | None]:
    """Project unit quad corners through mvp into screen points and bbox."""
    corners_local = [
        np.array([-0.5, 0.5, 0.0, 1.0], dtype=np.float32),
        np.array([-0.5, -0.5, 0.0, 1.0], dtype=np.float32),
        np.array([0.5, -0.5, 0.0, 1.0], dtype=np.float32),
        np.array([0.5, 0.5, 0.0, 1.0], dtype=np.float32),
    ]
    dst_points = []
    for corner in corners_local:
        clip_p = mvp @ corner
        w_clip = clip_p[3] if abs(clip_p[3]) > 1e-6 else 1e-6
        ndc_x = clip_p[0] / w_clip
        ndc_y = clip_p[1] / w_clip
        screen_x = (ndc_x + 1.0) * 0.5 * width
        screen_y = (1.0 - ndc_y) * 0.5 * height
        dst_points.append((float(screen_x), float(screen_y)))
    return dst_points, _layer_bounding_box(dst_points, width, height)


def _warp_layer_onto_canvas(
    canvas: Image.Image,
    image: Image.Image,
    dst_points: list[tuple[float, float]],
    bbox: tuple[int, int, int, int],
) -> None:
    """Perspective-warp the layer into its bbox and composite it."""
    min_x, min_y, max_x, max_y = bbox
    src_points = [
        (0.0, 0.0),
        (0.0, float(image.height)),
        (float(image.width), float(image.height)),
        (float(image.width), 0.0),
    ]
    dst_points_box = [(p[0] - min_x, p[1] - min_y) for p in dst_points]
    try:
        coeffs = find_perspective_coeffs(src_points, dst_points_box)
        warped = image.transform(
            (max_x - min_x, max_y - min_y),
            Image.Transform.PERSPECTIVE,
            coeffs,
            Image.Resampling.BILINEAR,
        )
        canvas.alpha_composite(warped, dest=(min_x, min_y))
    except (np.linalg.LinAlgError, OSError, TypeError, ValueError, ZeroDivisionError):
        pass


def _rasterize_visible_layer(
    canvas: Image.Image,
    layer: SceneLayer,
    view: np.ndarray,
    projection: np.ndarray,
    width: int,
    height: int,
) -> None:
    """Project, clip, and warp one visible layer onto the canvas."""
    image = load_texture_image(layer)
    width_px, height_px = image.size
    mvp = projection @ view @ _layer_model_matrix(layer, width_px, height_px)
    dst_points, bbox = _project_layer_corners(mvp, width, height)
    if bbox is None:
        return
    _warp_layer_onto_canvas(canvas, image, dst_points, bbox)


def render_scene_software(scene_frame: object) -> Image.Image:
    """Rasterize every visible layer of a frame onto a transparent canvas."""
    if not isinstance(scene_frame, SceneFrame):
        raise TypeError("scene_frame must be an instance of SceneFrame")

    width, height = scene_frame.output_size
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    view = look_at(scene_frame.camera)
    projection = perspective(scene_frame.camera, scene_frame.output_size)

    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _rasterize_visible_layer(canvas, layer, view, projection, width, height)

    return canvas
