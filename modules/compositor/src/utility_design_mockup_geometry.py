"""Pure design-mockup geometry: layer bounds, safe zone fit and canonical camera.

Stateless helpers only. Anything that touches the reveal or silhouette caches,
the texture registry, or another utility stays in
`capabilities_design_mockup.py`, because AES201 forbids a utility from
importing another utility.
"""

from collections.abc import Mapping, Sequence

from PIL import Image

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    animation_type_of,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH,
    SAFE_ZONE_MARGIN_PX,
    SAFE_ZONE_MARGIN_RATIO,
    SCENE_DEPTH_STEP,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Vector3,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)


def union_layer_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> tuple[int, int, int, int]:
    """Return the union of every extracted layer bounding box."""
    corners = [tuple(int(value) for value in data[0]) for data in layer_images.values()]
    lefts, tops, rights, bottoms = zip(*corners, strict=True)
    return min(lefts), min(tops), max(rights), max(bottoms)


def scene_position_for_bounds(
    bounds: tuple[int, int, int, int],
    z_index: int,
    canvas_size: tuple[int, int],
    scene_origin: tuple[int, int],
) -> Vector3:
    """Convert native bounds into a centered scene-space position."""
    canvas_width, canvas_height = canvas_size
    origin_x, origin_y = scene_origin
    center_x = (int(bounds[0]) + int(bounds[2])) / 2.0
    center_y = (int(bounds[1]) + int(bounds[3])) / 2.0
    return Vector3(
        x=center_x - origin_x - canvas_width / 2.0,
        y=canvas_height / 2.0 - (center_y - origin_y),
        z=float(z_index * SCENE_DEPTH_STEP),
    )


def validate_document_viewport(
    document_rect: tuple[int, int, int, int],
    document_viewport: tuple[float, float, float, float],
) -> None:
    """Reject placements that do not use the Photoshop runtime viewport."""
    if tuple(float(value) for value in document_rect) != document_viewport:
        raise ValueError(
            "Design Mockup placement must use the Photoshop runtime document viewport"
        )


def visible_alpha_bbox(
    mockup_name: str, raw_image: object
) -> tuple[int, int, int, int]:
    """Return the visible alpha bounding box of the mockup layer image."""
    if not isinstance(raw_image, Image.Image):
        raise TypeError(f"Mockup layer {mockup_name!r} is not a Pillow image")
    alpha_bbox = raw_image.getchannel("A").getbbox()
    if alpha_bbox is None:
        raise ValueError(f"Mockup layer {mockup_name!r} has no visible alpha pixels")
    return alpha_bbox


def mockup_source_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[float, float, float, float]:
    """Union the static mockup layer's alpha bbox with its native offset."""
    manifest_layer = next(
        (item for item in manifest_layers if animation_type_of(item) == "none"),
        manifest_layers[0],
    )
    layer_id = str(manifest_layer.get("id", ""))
    layer_data = layer_images.get(layer_id)
    if layer_data is None or manifest_layer.get("visible", True) is False:
        # A missing or hidden mockup layer has no pixels to bound; the safe
        # zone fits the remaining extracted artwork instead of failing.
        raise ValueError(f"Mockup layer {layer_id!r} is missing from PSD")
    native_bounds, payload = layer_data
    raw_image = payload.image if hasattr(payload, "image") else payload
    alpha_left, alpha_top, alpha_right, alpha_bottom = visible_alpha_bbox(
        layer_id, raw_image
    )
    return (
        float(native_bounds[0] + alpha_left),
        float(native_bounds[1] + alpha_top),
        float(native_bounds[0] + alpha_right),
        float(native_bounds[1] + alpha_bottom),
    )


def inset_safe_rect(
    output_size: tuple[int, int],
    document_safe_rect: tuple[float, float, float, float],
) -> tuple[float, float, float, float]:
    """Shrink the document safe rect by an output-proportional extra margin."""
    margin = max(SAFE_ZONE_MARGIN_PX, round(output_size[0] * SAFE_ZONE_MARGIN_RATIO))
    safe_rect = (
        document_safe_rect[0] + margin,
        document_safe_rect[1] + margin,
        document_safe_rect[2] - margin,
        document_safe_rect[3] - margin,
    )
    if safe_rect[2] <= safe_rect[0] or safe_rect[3] <= safe_rect[1]:
        raise ValueError("Photoshop Design Mockup safe area is not large enough")
    return safe_rect


def reference_camera(request: DesignMockupFrameRequest) -> CameraState:
    """Build the canonical, frame-independent camera used to size/anchor design planes.

    A stable anchor keeps the design inside the output safe zone while letting
    the visible per-frame camera move (zoom/pan) the artwork on screen.  This is
    the same camera the CanvasMapping references for its world scale, so the
    design neither drifts nor crops when the action camera pulls in for a close-up.
    """
    return CameraState(
        position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
        target=Vector3(0.0, 0.0, 0.0),
        focal_length=DEFAULT_FOCAL_LENGTH,
        near_clip=10.0,
        far_clip=40000.0,
    )


def design_scene_scale(request: DesignMockupFrameRequest) -> float:
    """Resolve the world scale that fits the scene inside the screen transform.

    Uses the canonical camera instead of the per-frame animated camera so the
    design keeps a stable world size.  The animated camera's zoom/pan then
    becomes a *visible* parallax cue rather than being cancelled by a matching
    per-frame world scale.  The canonical camera sits at the safe neutral
    distance with the default focal length, matching CanvasMapping defaults.
    """
    return request.mapping.safe_zone_world_scale(
        request.screen_transform.pixels_per_scene,
        reference_camera(request),
    )


__all__ = [
    "design_scene_scale",
    "inset_safe_rect",
    "mockup_source_bounds",
    "reference_camera",
    "scene_position_for_bounds",
    "union_layer_bounds",
    "validate_document_viewport",
    "visible_alpha_bbox",
]
