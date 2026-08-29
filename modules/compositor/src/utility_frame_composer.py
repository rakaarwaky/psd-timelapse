"""Stateless frame-composition helpers for Compositor capabilities."""

import math
import shutil
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.shared.src.common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CAMERA_DAMPING_FACTOR,
    CAMERA_ZOOM_MAX,
    CAMERA_ZOOM_MIN,
    REVEAL_AXIS_X,
    REVEAL_AXIS_Y,
    SILHOUETTE_CACHE_LIMIT,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    Scale3,
    SceneLayer,
    SceneTransform,
    Vector3,
    as_float,
    clean_layer_name,
    is_layer_active_at_frame,
    lru_lookup,
    lru_store,
    select_keyframe_at_frame,
    validate_visible_range,
)


def find_silhouette_layer(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[tuple[int, int, int, int], object] | None:
    """Find the first static manifest layer that has a rendered image."""
    for layer in manifest_layers:
        if str(layer.get("animation_type", "none")).lower() != "none":
            continue
        name = clean_layer_name(layer.get("name", ""))
        if name in layer_images:
            return layer_images[name]
    return None


def _get_keyframes_from_layer(
    animator_layer: object, key: str
) -> Sequence[object] | None:
    """Extract a valid keyframe sequence from an animator layer."""
    if not isinstance(animator_layer, Mapping):
        return None
    raw_keyframes = animator_layer.get(key, [])
    if (
        not isinstance(raw_keyframes, Sequence)
        or isinstance(raw_keyframes, (str, bytes))
    ):
        return None
    return raw_keyframes


def manifest_motion_keyframe(
    animator_layer: object, frame_index: int
) -> Mapping[str, object] | None:
    """Select the nearest Animator motion keyframe at a frame, clamped to range."""
    raw_keyframes = _get_keyframes_from_layer(animator_layer, "motion_keyframes")
    if not raw_keyframes:
        return None
    first_kf = raw_keyframes[0]
    if isinstance(first_kf, Mapping) and frame_index < as_float(first_kf.get("frame"), 0.0):
        return first_kf
    last_kf = raw_keyframes[-1]
    if isinstance(last_kf, Mapping) and frame_index > as_float(last_kf.get("frame"), 0.0):
        return last_kf
    for kf in reversed(raw_keyframes):
        if isinstance(kf, Mapping) and as_float(kf.get("frame"), 0.0) <= frame_index:
            return kf
    return first_kf if isinstance(first_kf, Mapping) else None


def camera_target_for_layer(
    manifest_layer: Mapping[str, object],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    scene_size: tuple[int, int],
) -> tuple[float, float, float]:
    """Compute a camera target from native layer geometry and active motion."""
    name = clean_layer_name(manifest_layer.get("name", ""))
    layer_data = layer_images.get(name)
    if layer_data is None:
        return scene_size[0] / 2.0, scene_size[1] / 2.0, 1.0
    bounds, _ = layer_data
    center_x = (bounds[0] + bounds[2]) / 2.0
    center_y = (bounds[1] + bounds[3]) / 2.0
    animator_layer = animator_layers.get(str(manifest_layer.get("id", name)), {})
    keyframe = manifest_motion_keyframe(animator_layer, frame_index)
    if keyframe:
        center_x = as_float(keyframe.get("x"), center_x)
        center_y = as_float(keyframe.get("y"), center_y)
    return center_x, center_y, 1.05


def _layer_transition_weights(
    manifest_layers: Sequence[Mapping[str, object]],
    frame_index: int,
    transition_frames: int = 16,
) -> dict[int, float]:
    """Compute blending weights between adjacent animated layers across transitions."""
    animated: list[tuple[int, int, int]] = []
    for idx, layer in enumerate(manifest_layers):
        if str(layer.get("animation_type", "none")).lower() != "none":
            raw_vr = layer.get("visible_range")
            vr = raw_vr if isinstance(raw_vr, (list, tuple)) and len(raw_vr) == 2 else [0, 999999]
            animated.append((idx, int(vr[0]), int(vr[1])))
    if not animated:
        return {}
    for i in range(len(animated) - 1):
        curr_idx, _, c_end = animated[i]
        next_idx, _, _ = animated[i + 1]
        boundary = c_end
        trans_start = boundary - transition_frames // 2
        trans_end = boundary + transition_frames // 2
        if trans_start <= frame_index <= trans_end and trans_end > trans_start:
            t = (frame_index - trans_start) / (trans_end - trans_start)
            w_next = 0.5 * (1.0 - math.cos(math.pi * t))
            w_curr = 1.0 - w_next
            return {curr_idx: w_curr, next_idx: w_next}
    for idx, start, end in animated:
        if start <= frame_index <= end:
            return {idx: 1.0}
    return {animated[-1][0]: 1.0}


def compute_frame_camera_state(
    manifest_layers: Sequence[Mapping[str, object]],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    animator_layers: Mapping[str, object],
    frame_index: int,
    scene_size: tuple[int, int],
    scene_origin: tuple[int, int],
    scene_scale: float,
    camera_distance: float,
) -> CameraState:
    """Compute camera target and position for the active frame with smooth transitions."""
    weights = _layer_transition_weights(manifest_layers, frame_index)
    if not weights:
        return CameraState(
            position=Vector3(0.0, 0.0, camera_distance), target=Vector3()
        )
    total_focus_x = 0.0
    total_focus_y = 0.0
    total_zoom = 0.0
    for idx, weight in weights.items():
        fx, fy, zoom = camera_target_for_layer(
            manifest_layers[idx],
            layer_images,
            animator_layers,
            frame_index,
            scene_size,
        )
        total_focus_x += fx * weight
        total_focus_y += fy * weight
        total_zoom += zoom * weight

    raw_target = Vector3(
        (total_focus_x - scene_origin[0] - scene_size[0] / 2.0) * scene_scale,
        (scene_size[1] / 2.0 - (total_focus_y - scene_origin[1])) * scene_scale,
        0.0,
    )
    target = Vector3(
        raw_target.x * CAMERA_DAMPING_FACTOR,
        raw_target.y * CAMERA_DAMPING_FACTOR,
        0.0,
    )
    limited_zoom = min(max(total_zoom, CAMERA_ZOOM_MIN), CAMERA_ZOOM_MAX)
    return CameraState(
        position=Vector3(target.x, target.y, camera_distance / limited_zoom),
        target=target,
    )


def manifest_brush_progress(animator_layer: object, frame_index: int) -> float:
    """Return the active brush pressure/progress at a frame."""
    raw_keyframes = _get_keyframes_from_layer(animator_layer, "brush_keyframes")
    if not raw_keyframes:
        return 1.0
    selected = select_keyframe_at_frame(raw_keyframes, frame_index)
    if selected is None:
        return 0.0
    return min(
        max(as_float(selected.get("pressure", selected.get("progress")), 0.0), 0.0), 1.0
    )


def manifest_clip_progress(
    manifest_layer: Mapping[str, object], frame_index: int, fps: float = 30.0
) -> float:
    """Return post-reveal silhouette clip progress for a manifest layer."""
    visible_range = manifest_layer.get("visible_range", [0, 0])
    validated = validate_visible_range(visible_range)
    if validated is None:
        return 1.0
    start_frame, end_frame = validated
    clip_duration = as_float(manifest_layer.get("clip_duration"), 0.0)
    if clip_duration <= 0.0:
        return 1.0
    clip_frames = round(clip_duration * fps)
    reveal_end_frame = end_frame - clip_frames
    if frame_index < max(start_frame, reveal_end_frame):
        return 0.0
    if frame_index >= end_frame:
        return 1.0
    return (frame_index - reveal_end_frame) / max(clip_frames, 1)


def _reveal_axis(direction: str) -> str:
    """Return the frontier axis for a brush source direction."""
    return REVEAL_AXIS_Y if direction in {"top", "bottom"} else REVEAL_AXIS_X


def _axis_spans(width: int, height: int, axis: str) -> tuple[int, int]:
    """Return the (frontier_span, cross_span) pair for a reveal axis."""
    return (height, width) if axis == REVEAL_AXIS_Y else (width, height)


def _compute_soft_edge_offset(frontier: int, step: int, forward: bool) -> int:
    """Return the pixel offset for one soft-edge step."""
    return frontier + step if forward else frontier - step


def _soft_edge_line(
    draw: ImageDraw.ImageDraw,
    offset: int,
    alpha: int,
    cross: int,
    axis: str,
) -> None:
    """Draw a single soft-edge line at ``offset`` along ``axis``."""
    if axis == REVEAL_AXIS_Y:
        draw.line([(0, offset), (cross, offset)], fill=alpha)
    else:
        draw.line([(offset, 0), (offset, cross)], fill=alpha)


def _soft_edge(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    frontier: int,
    radius: int,
    forward: bool,
    axis: str,
) -> None:
    """Fade the brush frontier over ``radius`` pixels along ``axis``."""
    span, cross = _axis_spans(width, height, axis)
    for step in range(radius):
        alpha = int(255 * (1.0 - step / radius))
        offset = _compute_soft_edge_offset(frontier, step, forward)
        if 0 <= offset < span:
            _soft_edge_line(draw, offset, alpha, cross, axis)


def _reveal_rectangle(
    span: int,
    cross: int,
    frontier: int,
    forward: bool,
    axis: str,
) -> tuple[int, int, int, int]:
    """Return the filled reveal rectangle for one axis direction."""
    start = 0 if forward else span - frontier
    end = frontier if forward else span
    rectangle = (
        (0, start, cross, end)
        if axis == REVEAL_AXIS_Y
        else (start, 0, end, cross)
    )
    return rectangle


def _draw_reveal(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    progress: float,
    edge_radius: int,
    forward: bool,
    axis: str,
) -> None:
    """Draw a directional brush reveal along ``axis`` with a soft edge."""
    span, cross = _axis_spans(width, height, axis)
    frontier = int(span * progress)
    draw.rectangle(_reveal_rectangle(span, cross, frontier, forward, axis), fill=255)
    soft_frontier = frontier if forward else span - frontier
    _soft_edge(draw, width, height, soft_frontier, edge_radius, forward, axis)


def _apply_mask_to_image(image: Image.Image, mask: Image.Image) -> Image.Image:
    """Apply an alpha mask to an RGBA image."""
    orig_rgba = image.convert("RGBA")
    orig_alpha = orig_rgba.getchannel("A")
    mask_np = np.asarray(mask, dtype=np.float32) / 255.0
    orig_np = np.asarray(orig_alpha, dtype=np.float32)
    final_alpha = (mask_np * orig_np).astype(np.uint8)
    rendered = orig_rgba.copy()
    rendered.putalpha(Image.fromarray(final_alpha, mode="L"))
    return rendered


def apply_brush_reveal(
    image: Image.Image,
    progress: float,
    motion: str,
    source_direction: str,
    brush_size: float,
) -> Image.Image:
    """Apply a directional soft-edge brush reveal to a brush-animated image.

    ``progress`` drives the reveal frontier; ``brush_size`` sets the
    soft-edge radius at the frontier (FR-003 brush semantics).
    """
    del motion
    if progress >= 1.0:
        return image
    if progress <= 0.0:
        return Image.new("RGBA", image.size, (0, 0, 0, 0))
    mask = Image.new("L", image.size, 0)
    draw = ImageDraw.Draw(mask)
    width, height = image.size
    direction = source_direction.lower()
    edge_radius = max(int(brush_size), 1)
    _draw_reveal(
        draw,
        width,
        height,
        progress,
        edge_radius,
        direction in {"top", "left"},
        _reveal_axis(direction),
    )
    return _apply_mask_to_image(image, mask)


_silhouette_alpha_cache: OrderedDict[
    int, Image.Image
] = OrderedDict()


def _get_cached_silhouette_alpha(
    silhouette_image: Image.Image,
) -> Image.Image:
    key = id(silhouette_image)
    cached = lru_lookup(_silhouette_alpha_cache, key)
    if cached is not None:
        return cached
    alpha = silhouette_image.convert("RGBA").getchannel("A")
    lru_store(_silhouette_alpha_cache, key, alpha, SILHOUETTE_CACHE_LIMIT)
    return alpha


def _build_wipe_mask(
    width: int,
    height: int,
    progress: float,
    source_direction: str,
) -> np.ndarray:
    """Build a directional wipe factor array for partial clipping."""
    mask = Image.new("L", (width, height), 255)
    draw = ImageDraw.Draw(mask)
    direction = source_direction.lower()
    if direction in {"left", "right"}:
        wipe_width = int(width * progress)
        if direction == "left":
            draw.rectangle((0, 0, wipe_width, height), fill=0)
        else:
            draw.rectangle((width - wipe_width, 0, width, height), fill=0)
    else:
        wipe_height = int(height * progress)
        if direction == "top":
            draw.rectangle((0, 0, width, wipe_height), fill=0)
        else:
            draw.rectangle((0, height - wipe_height, width, height), fill=0)
    return np.asarray(mask, dtype=np.float32) / 255.0


def _paste_silhouette_piece(
    sil_mask: Image.Image,
    sil_full_alpha: Image.Image,
    crop_left: int,
    crop_top: int,
) -> None:
    """Paste the intersecting silhouette region onto the mask."""
    sil_w, sil_h = sil_full_alpha.size
    intersect_left = max(0, crop_left)
    intersect_top = max(0, crop_top)
    intersect_right = min(sil_w, crop_left + sil_mask.width)
    intersect_bottom = min(sil_h, crop_top + sil_mask.height)
    if intersect_right > intersect_left and intersect_bottom > intersect_top:
        piece = sil_full_alpha.crop(
            (intersect_left, intersect_top, intersect_right, intersect_bottom)
        )
        sil_mask.paste(piece, (intersect_left - crop_left, intersect_top - crop_top))


def _build_silhouette_mask(
    width: int,
    height: int,
    destination: tuple[int, int],
    silhouette_bbox: tuple[int, int, int, int],
    sil_full_alpha: Image.Image,
) -> Image.Image:
    """Crop the silhouette alpha to the destination region."""
    sil_mask = Image.new("L", (width, height), 0)
    crop_left = destination[0] - silhouette_bbox[0]
    crop_top = destination[1] - silhouette_bbox[1]
    _paste_silhouette_piece(sil_mask, sil_full_alpha, crop_left, crop_top)
    return sil_mask


def _blend_alpha_with_wipe(
    curr_alpha: np.ndarray,
    clipped_alpha: np.ndarray,
    wipe_factor: np.ndarray | None,
) -> np.ndarray:
    """Blend current alpha with clipped alpha using optional wipe factor."""
    if wipe_factor is None:
        return clipped_alpha.astype(np.uint8)
    return (
        curr_alpha * wipe_factor + clipped_alpha * (1.0 - wipe_factor)
    ).astype(np.uint8)


def _compose_silhouette_alpha(
    image: Image.Image,
    destination: tuple[int, int],
    silhouette_bbox: tuple[int, int, int, int],
    sil_full_alpha: Image.Image,
    wipe_factor: np.ndarray | None,
) -> Image.Image:
    """Compose the silhouette-masked alpha onto the image."""
    width, height = image.size
    sil_mask = _build_silhouette_mask(
        width, height, destination, silhouette_bbox, sil_full_alpha
    )
    curr_alpha = np.asarray(image.getchannel("A"), dtype=np.float32)
    clipped_alpha = np.minimum(curr_alpha, np.asarray(sil_mask, dtype=np.float32))
    rendered = image.copy()
    rendered.putalpha(Image.fromarray(
        _blend_alpha_with_wipe(curr_alpha, clipped_alpha, wipe_factor), mode="L"
    ))
    return rendered


def clip_brush_to_silhouette(
    image: Image.Image,
    destination: tuple[int, int],
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    clip_progress: float,
    motion: str,
    source_direction: str,
) -> Image.Image:
    """Clip an animated layer against a static silhouette during its hold phase."""
    del motion
    if clip_progress <= 0.0 or silhouette_layer is None:
        return image
    silhouette_bbox, silhouette_image = silhouette_layer
    if not isinstance(silhouette_image, Image.Image):
        return image
    width, height = image.size
    wipe_factor = None
    clamped_progress = min(1.0, max(0.0, clip_progress))
    if clamped_progress < 1.0:
        wipe_factor = _build_wipe_mask(
            width, height, clamped_progress, source_direction
        )

    sil_full_alpha = _get_cached_silhouette_alpha(silhouette_image)
    return _compose_silhouette_alpha(
        image, destination, silhouette_bbox, sil_full_alpha, wipe_factor
    )


def find_active_animated_layer(
    manifest_layers: Sequence[Mapping[str, object]], frame_index: int
) -> tuple[int, Mapping[str, object]] | None:
    """Return the index and mapping of the first animated layer active at a frame."""
    for index, layer in enumerate(manifest_layers):
        if is_layer_active_at_frame(layer, frame_index):
            return index, layer
    return None


def active_camera_layer_index(
    manifest_layers: Sequence[Mapping[str, object]], frame_index: int
) -> int | None:
    """Return the first animated layer active at a frame."""
    found = find_active_animated_layer(manifest_layers, frame_index)
    return None if found is None else found[0]





def archive_run_manifests(
    source_path: Path,
    scripting_manifest_path: Path,
    animator_manifest_path: Path,
    target_dir: Path | None = None,
) -> None:
    """Copy run manifests into the per-PSD XDG manifest folder."""
    if target_dir is not None:
        manifests_dir = (
            target_dir if target_dir.name == "manifest" else target_dir / "manifest"
        )
    else:
        manifests_dir = XDGPaths.psd_output_dir(source_path.stem) / "manifest"
    manifests_dir.mkdir(parents=True, exist_ok=True)
    for source_name, archived_name in (
        (scripting_manifest_path, "scripting-manifest.json"),
        (animator_manifest_path, "animator-manifest.json"),
    ):
        target_file = manifests_dir / archived_name
        if source_name.resolve() != target_file.resolve():
            shutil.copyfile(source_name, target_file)


_ROOT_LAYERS_CACHE: dict[
    tuple[str, float], dict[str, tuple[tuple[int, int, int, int], object]]
] = {}


def _composite_group_fallback(group) -> Image.Image | None:
    """Manually alpha composite visible child layers of a group if aggdraw/composite fails."""
    bbox = getattr(group, "bbox", None)
    if not bbox:
        return None
    w, h = int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])
    if w <= 0 or h <= 0:
        return None
    group_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    descendants = getattr(group, "descendants", None)
    if not callable(descendants):
        return group_img
    for sub in descendants():
        if getattr(sub, "is_group", lambda: False)():
            continue
        if not getattr(sub, "visible", True):
            continue
        sub_img = None
        try:
            sub_img = sub.composite()
        except (OSError, RuntimeError, TypeError, ValueError, ImportError):
            if hasattr(sub, "topil"):
                try:
                    sub_img = sub.topil()
                except (OSError, RuntimeError, TypeError, ValueError, ImportError):
                    sub_img = None
        if sub_img is not None:
            sub_rgba = sub_img.convert("RGBA")
            sub_left = getattr(sub, "left", bbox[0])
            sub_top = getattr(sub, "top", bbox[1])
            offset_x = int(sub_left - bbox[0])
            offset_y = int(sub_top - bbox[1])
            if (
                offset_x >= 0
                and offset_y >= 0
                and offset_x + sub_rgba.width <= w
                and offset_y + sub_rgba.height <= h
            ):
                group_img.alpha_composite(sub_rgba, (offset_x, offset_y))
            else:
                group_img.paste(sub_rgba, (offset_x, offset_y), sub_rgba)
    return group_img


def _try_get_layer_image(layer) -> Image.Image | None:
    """Return a composite image for a PSD layer, falling back to topil()."""
    try:
        image = layer.composite()
    except (ImportError, OSError, RuntimeError, ValueError):
        image = None
    if image is None and hasattr(layer, "topil"):
        try:
            image = layer.topil()
        except (ImportError, OSError, RuntimeError, ValueError):
            image = None
    if image is None and getattr(layer, "is_group", lambda: False)():
        image = _composite_group_fallback(layer)
    return image


def _process_psd_layer(
    layer,
) -> tuple[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Extract name, bbox, and RGBA image from a PSD layer."""
    image = _try_get_layer_image(layer)
    if image is None:
        raise ValueError(f"PSD layer is empty: {layer.name!r}")
    bbox = layer.bbox
    if bbox is None:
        raise ValueError(f"PSD layer has no bounds: {layer.name!r}")
    name = clean_layer_name(layer.name)
    return name, (bbox, image.convert("RGBA"))


def load_psd_root_layers(
    source_path: Path,
) -> dict[str, tuple[tuple[int, int, int, int], object]]:
    """Extract RGB composite images and bounding boxes from root PSD layers."""
    mtime = source_path.stat().st_mtime if source_path.is_file() else 0.0
    cache_key = (str(source_path.resolve()), mtime)
    if cache_key in _ROOT_LAYERS_CACHE:
        return _ROOT_LAYERS_CACHE[cache_key]

    psd = PSDImage.open(source_path)
    result: dict[str, tuple[tuple[int, int, int, int], object]] = {}
    for layer in psd:
        name, data = _process_psd_layer(layer)
        result[name] = data
    _ROOT_LAYERS_CACHE[cache_key] = result
    return result


def scale_scene_layers(
    layers: Sequence[SceneLayer], scale: float
) -> tuple[SceneLayer, ...]:
    """Scale every scene plane position and size into world units."""
    if scale <= 0.0:
        raise ValueError("Scene scale must be positive")
    return tuple(
        SceneLayer(
            layer_id=layer.layer_id,
            name=layer.name,
            kind=layer.kind,
            texture_path=layer.texture_path,
            transform=SceneTransform(
                position=Vector3(
                    layer.transform.position.x * scale,
                    layer.transform.position.y * scale,
                    layer.transform.position.z,
                ),
                rotation=layer.transform.rotation,
                scale=Scale3(
                    layer.transform.scale.x * scale,
                    layer.transform.scale.y * scale,
                    layer.transform.scale.z,
                ),
            ),
            opacity=layer.opacity,
            blend_mode=layer.blend_mode,
            mask_texture_path=layer.mask_texture_path,
            visible=layer.visible,
        )
        for layer in layers
    )


def anchor_scene_layers(
    layers: Sequence[SceneLayer], anchors_by_z: Mapping[float, Vector3]
) -> tuple[SceneLayer, ...]:
    """Anchor every scaled plane to its depth-specific camera anchor."""
    anchored: list[SceneLayer] = []
    for layer in layers:
        anchor = anchors_by_z.get(layer.transform.position.z)
        if anchor is None:
            raise ValueError(
                f"Missing camera anchor for layer depth {layer.transform.position.z}"
            )
        position = layer.transform.position
        anchored.append(
            SceneLayer(
                layer.layer_id,
                layer.name,
                layer.kind,
                layer.texture_path,
                SceneTransform(
                    position=Vector3(
                        position.x + anchor.x, position.y + anchor.y, position.z
                    ),
                    rotation=layer.transform.rotation,
                    scale=layer.transform.scale,
                ),
                layer.opacity,
                layer.blend_mode,
                layer.mask_texture_path,
                layer.visible,
            )
        )
    return tuple(anchored)


__all__ = [
    "active_camera_layer_index",
    "anchor_scene_layers",
    "apply_brush_reveal",
    "archive_run_manifests",
    "camera_target_for_layer",
    "clip_brush_to_silhouette",
    "compute_frame_camera_state",
    "find_active_animated_layer",
    "find_silhouette_layer",
    "load_psd_root_layers",
    "manifest_brush_progress",
    "manifest_clip_progress",
    "manifest_motion_keyframe",
    "scale_scene_layers",
]
