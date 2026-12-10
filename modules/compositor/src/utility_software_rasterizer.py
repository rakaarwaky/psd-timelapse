"""CPU software rasterizer for 2.5D scene frames."""

import numpy as np
from PIL import Image

from modules.compositor.src.taxonomy_compositor_blend_vo import blend_nonnormal
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    SurfaceImageResolver,
    layer_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
)
from modules.renderer.src.taxonomy_renderer_warp_vo import (
    _cached_perspective_coeffs,
    _project_layer_corners,
)

# The perspective-warp math now lives in the shared taxonomy VO
# ``taxonomy_renderer_warp_vo`` (a utility may not import a sibling utility);
# the names are re-exported here so existing call sites and the regression
# test's monkeypatch target keep working unchanged.
__all__ = [
    "_blend_nonnormal",
    "_cached_perspective_coeffs",
    "_project_layer_corners",
    "_warp_layer_onto_canvas",
    "render_scene_software",
]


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


def _blend_nonnormal(
    base_img: Image.Image, overlay_img: Image.Image, mode: str
) -> Image.Image:
    """Blend *overlay_img* over *base_img* with a non-normal Photoshop blend mode.

    Delegates to the shared taxonomy VO so the CPU software rasterizer and the
    GPU rasterizer's CPU-composite fallback compute identical per-channel
    values (the math home is ``taxonomy_compositor_blend_vo``; see its module
    docstring for the AES201 rationale).
    """
    return blend_nonnormal(base_img, overlay_img, mode)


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
    # UI composite: the CPU path composites the rows strip onto the shell
    # in memory (the old behaviour), since the CPU has no FBO to do a
    # single-pass GPU composite.  The GPU rasterizer handles this in a
    # single FBO blit + quad draw instead.
    if layer.ui_composite is not None:
        rows_image, (offset_x, offset_y) = layer.ui_composite
        if rows_image is not None and (offset_x != 0 or offset_y != 0):
            image = image.copy()
            image.alpha_composite(rows_image, dest=(offset_x, offset_y))
            width_px, height_px = image.size
    width_px, height_px = image.size
    mvp = projection @ view @ layer_model_matrix(layer, width_px, height_px)
    dst_points, bbox = _project_layer_corners(mvp, width, height)
    if bbox is None:
        return
    if layer.blend_mode != "normal":
        min_x, min_y, max_x, max_y = bbox
        region = canvas.crop((min_x, min_y, max_x, max_y))
        # Warp the layer into the bbox region so it matches the region size
        # before blending; blend_nonnormal requires same-size RGBA inputs.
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
        except (np.linalg.LinAlgError, OSError, TypeError, ValueError, ZeroDivisionError):
            warped = image.resize((max_x - min_x, max_y - min_y), Image.Resampling.BILINEAR)
        blended = _blend_nonnormal(region, warped, layer.blend_mode)
        # ``blended`` already carries the correct source-over alpha from
        # ``blend_nonnormal``; use ``alpha_composite`` (which honours that
        # alpha) rather than ``paste(mask=blended)`` which would double-
        # apply alpha and darken / blacken the layer edges.
        canvas.alpha_composite(blended, (min_x, min_y))
    else:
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
