"""CPU software rasterizer for 2.5D scene frames."""

import functools

import numpy as np
from PIL import Image

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.shared.src.renderer.contract_rasterizer_protocol import (
    RasterizerProtocol,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    PERSPECTIVE_COEFF_CACHE_LIMIT,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    SurfaceImageResolver,
    layer_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
)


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


@functools.lru_cache(maxsize=PERSPECTIVE_COEFF_CACHE_LIMIT)
def _cached_perspective_coeffs(
    src_points: tuple[tuple[float, float], ...],
    dst_points: tuple[tuple[float, float], ...],
) -> tuple[float, ...]:
    """Return the perspective coefficients for one point pair, memoized.

    Only successful solves are cached: ``find_perspective_coeffs`` raises
    ``LinAlgError`` on a degenerate quad, and the exception propagates to the
    caller exactly as it does without the cache.
    """
    return find_perspective_coeffs(list(src_points), list(dst_points))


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
        coeffs = _cached_perspective_coeffs(tuple(src_points), tuple(dst_points_box))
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
    surface_manager: SurfaceImageResolver | None,
) -> None:
    """Project, clip, and warp one visible layer onto the canvas."""
    if surface_manager is not None:
        image = surface_manager.resolve_layer_image(layer)
    else:
        image = resolve_layer_pixels(layer)
    width_px, height_px = image.size
    mvp = projection @ view @ layer_model_matrix(layer, width_px, height_px)
    dst_points, bbox = _project_layer_corners(mvp, width, height)
    if bbox is None:
        return
    _warp_layer_onto_canvas(canvas, image, dst_points, bbox)


def render_scene_software(
    scene_frame: object,
    surface_manager: SurfaceImageResolver | None = None,
) -> Image.Image:
    """Rasterize every visible layer of a frame onto a transparent canvas.

    With a surface manager the layer pixels come from its shared cache; the
    decoded image is composited read-only, so no copy is taken.
    """
    if not isinstance(scene_frame, SceneFrame):
        raise TypeError("scene_frame must be an instance of SceneFrame")

    width, height = scene_frame.output_size
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    view = look_at(scene_frame.camera)
    projection = perspective(scene_frame.camera, scene_frame.output_size)

    for layer in scene_frame.layers:
        if not layer.visible:
            continue
        _rasterize_visible_layer(
            canvas, layer, view, projection, width, height, surface_manager
        )

    return canvas


class SoftwareRasterizerAdapter(RasterizerProtocol):
    """Concrete ``RasterizerProtocol`` over the CPU software rasterizer.

    The Compositor debug capability depends on the shared
    ``RasterizerProtocol`` contract, not on this module directly, so the
    compositor -> renderer implementation edge is restored to
    compositor -> shared contract <- renderer.
    """

    def __init__(self, surface_manager: SurfaceImageResolver | None = None) -> None:
        self._surface_manager = surface_manager

    def rasterize(self, scene_frame: SceneFrame) -> Image.Image:
        return render_scene_software(scene_frame, self._surface_manager)
