"""Regression: cursor/brush overlay must track the CAMERA-PROJECTED artwork.

Bug (t_9f672973, 3rd complaint round — POSITION, not visibility): the
interaction overlay mapped its scene points through the STATIC
ScreenSpaceTransform (screen space at the camera rest pose) while the
artwork planes are projected by the animated camera (pan/zoom). The cursor
parked at a frozen y~1840 inside the Layers-panel chrome while the artwork
visible through the document hole sat at y 259..1029 (video measurement at
b552a27: visible art center (540, 644) at f215, (540, 792) at f240,
(540, 764) at f280), and the brush ring stood still at x~194..283 while its
artwork column projected at x 460..620 and later panned fully off-frame.

Fix contract: with a per-frame camera context the overlay projects its anchor
through the frame's live planes —
- drag pointer (t_3e6d8eee, supersedes the centroid gate of t_9f672973): the
  arrow TIP at the RECORDED keyframe point (motion/drag keyframe, the same
  value the artwork plane's delta consumes) projected through the active
  layer's own plane quad, clamped along the path so the glyph stays inside
  the document hole. The recording (manifest, PRD 2.4) is the single source
  of truth — the artwork's visible-footprint CENTROID is NOT; parking on it
  erased the recorded grip offset (measured desync 207-480 px on the fixture
  drag frames f215-f260);
- brush ring: the reveal-frontier texture point projected through the
  active layer's own plane; when the artwork leaves the frame the ring
  leaves WITH it.
Ground truth here goes through the renderer's own view/projection matrices
(look_at/perspective/layer_model_matrix) against the same plane geometry the
orchestrator renders, never through the capability under test.

Frames come from the REAL orchestrator on fixtures/sycan-front-shirt.psd —
nothing in the coordinate path is mocked.
"""

import math
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.compositor.src.utility_brush_reveal import manifest_brush_progress
from modules.compositor.src.utility_camera_framing import (
    manifest_motion_keyframe,
)
from modules.compositor.src.utility_manifest_ui import brush_cursor_position
from modules.compositor.src.utility_texture_registry import peek_texture
from modules.renderer.src.utility_software_rasterizer import render_scene_software
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    InteractionFrameContext,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    as_float,
    clean_layer_name,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    layer_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
)

FIXTURE_PSD = Path("fixtures/sycan-front-shirt.psd")
DOC_RECT = (109, 259, 971, 1358)
LAYERS_PANEL_TOP = DOC_RECT[3]
BRUSH_FRAMES = (35, 60, 90, 119, 150)
DRAG_FRAMES = (215, 240, 260, 280, 310)
GATE_FRAMES = BRUSH_FRAMES + DRAG_FRAMES
TOLERANCE_PX = 40.0
# Artwork planes = design mockup planes (shirt base + design reveals).
ARTWORK_KINDS = (SceneLayerKind.MOCKUP, SceneLayerKind.DESIGN)
# Arrow-tip hotspot inside the 96px pointer tile (alpha>128 bbox min, measured
# on assets/macos_cursor.png after LANCZOS resize) — the point that must land
# on the recorded keyframe, like a real OS cursor hotspot.
POINTER_HOTSPOT = (4.0, 5.0)
POINTER_SIZE = 96.0

_container = CompositorContainer()
_compositor = _container.orchestrator
_SCENE = _compositor.prepare_scene(
    FIXTURE_PSD, Path("~/.local/share/psd-timelapse/probe-overlay-tests").expanduser()
)
_FRAMES: dict[int, SceneFrame] = {
    frame.frame_index: frame
    for frame in _compositor.iter_frames(_SCENE)
    if frame.frame_index in GATE_FRAMES
}


# ── Independent ground truth (renderer matrices, never the capability) ─────
def _project_points(frame: SceneFrame, points: list[np.ndarray]) -> list[tuple[float, float]]:
    mvp = perspective(frame.camera, frame.output_size) @ look_at(frame.camera)
    out: list[tuple[float, float]] = []
    for point in points:
        clip = mvp @ point
        wc = clip[3] if abs(clip[3]) > 1e-6 else 1e-6
        width, height = frame.output_size
        out.append(
            (
                float((clip[0] / wc + 1.0) * 0.5 * width),
                float((1.0 - clip[1] / wc) * 0.5 * height),
            )
        )
    return out


def _plane_screen_bbox(
    frame: SceneFrame, plane: SceneLayer
) -> tuple[float, float, float, float]:
    image = resolve_layer_pixels(plane)
    matrix = layer_model_matrix(plane, image.size[0], image.size[1])
    corners = [
        matrix @ np.array([lx, ly, 0.0, 1.0], dtype=np.float32)
        for lx, ly in ((-0.5, 0.5), (-0.5, -0.5), (0.5, -0.5), (0.5, 0.5))
    ]
    pts = _project_points(frame, corners)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _artwork_planes(frame: SceneFrame) -> list[SceneLayer]:
    return [
        layer
        for layer in frame.layers
        if layer.kind in ARTWORK_KINDS and layer.visible
    ]


def _visible_art_center(frame: SceneFrame) -> tuple[float, float] | None:
    """Center of the union of projected art quads clipped to the hole — the
    'dragged artwork' region the PM measured in the rendered video."""
    union: tuple[float, float, float, float] | None = None
    for plane in _artwork_planes(frame):
        x0, y0, x1, y1 = _plane_screen_bbox(frame, plane)
        cx0, cy0 = max(x0, DOC_RECT[0]), max(y0, DOC_RECT[1])
        cx1, cy1 = min(x1, DOC_RECT[2]), min(y1, DOC_RECT[3])
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        union = (
            (cx0, cy0, cx1, cy1)
            if union is None
            else (
                min(union[0], cx0),
                min(union[1], cy0),
                max(union[2], cx1),
                max(union[3], cy1),
            )
        )
    if union is None:
        return None
    return (union[0] + union[2]) / 2.0, (union[1] + union[3]) / 2.0


def _active_animated_layer(frame: SceneFrame) -> tuple[SceneLayer, dict]:
    """Design plane the overlay draws for this frame, with its manifest layer."""
    by_id = {layer.layer_id: layer for layer in frame.layers}
    for manifest in _SCENE.manifest_layers:
        anim = str(manifest.get("animation_type", "none")).lower()
        vr = manifest.get("visible_range", [0, 0])
        if anim in ("brush", "drag") and int(vr[0]) <= frame.frame_index <= int(vr[1]):
            return by_id[str(manifest["id"])], manifest
    raise AssertionError(f"no animated layer active at f={frame.frame_index}")


def _expected_brush_point(frame: SceneFrame) -> tuple[float, float]:
    """Reveal-frontier texture point projected through the live layer plane."""
    plane, manifest = _active_animated_layer(frame)
    assert str(manifest["animation_type"]).lower() == "brush"
    animator_layer = _SCENE.animator_layers.get(str(manifest["id"]), {})
    bbox, raw_image = _SCENE.layer_images[clean_layer_name(str(manifest["name"]))]
    assert isinstance(raw_image, Image.Image)
    progress = manifest_brush_progress(animator_layer, frame.frame_index)
    # Frontier WITHOUT motion delta: the live plane already carries the delta.
    point = brush_cursor_position(
        (int(bbox[0]), int(bbox[1])),
        raw_image.size,
        progress,
        str(manifest.get("source_direction", "")),
        str(manifest.get("motion", "")),
    )
    image = resolve_layer_pixels(plane)
    width_px, height_px = image.size
    local_x = (point[0] - bbox[0]) / max(bbox[2] - bbox[0], 1) - 0.5
    local_y = 0.5 - (point[1] - bbox[1]) / max(bbox[3] - bbox[1], 1)
    matrix = layer_model_matrix(plane, width_px, height_px)
    return _project_points(
        frame, [matrix @ np.array([local_x, local_y, 0.0, 1.0], dtype=np.float32)]
    )[0]


def _expected_pointer_point(frame: SceneFrame) -> tuple[float, float]:
    """Recorded keyframe point projected through the live drag plane.

    Independent ground truth (renderer matrices, never the capability under
    test). The keyframe x,y are Base Canvas px; the plane center carries
    delta = keyframe - bounds_center (the centrally-locked contract in
    CanvasMapping.animator_keyframe_delta), so the recorded point's plane-
    local UV is (kf - moved_destination) / texture_size — exactly what the
    artwork sees under the grip.
    """
    plane = None
    manifest = None
    for candidate in _SCENE.manifest_layers:
        anim = str(candidate.get("animation_type", "none")).lower()
        vr = candidate.get("visible_range", [0, 0])
        if anim == "drag" and int(vr[0]) <= frame.frame_index <= int(vr[1]):
            by_id = {layer.layer_id: layer for layer in frame.layers}
            plane = by_id[str(candidate["id"])]
            manifest = candidate
            break
    assert plane is not None and manifest is not None, (
        f"no drag layer active at f={frame.frame_index}"
    )
    animator_layer = _SCENE.animator_layers.get(str(manifest["id"]), {})
    keyframe = manifest_motion_keyframe(animator_layer, frame.frame_index)
    assert keyframe is not None
    bounds = manifest["bounds"]
    assert isinstance(bounds, Mapping)
    bbox, raw_image = _SCENE.layer_images[clean_layer_name(str(manifest["name"]))]
    assert isinstance(raw_image, Image.Image)
    center_x = as_float(bounds.get("x")) + as_float(bounds.get("width")) / 2.0
    center_y = as_float(bounds.get("y")) + as_float(bounds.get("height")) / 2.0
    delta_x = as_float(keyframe.get("x")) - center_x
    delta_y = as_float(keyframe.get("y")) - center_y
    destination = (bbox[0] + delta_x, bbox[1] + delta_y)
    texture_w, texture_h = resolve_layer_pixels(plane).size
    local_u = (as_float(keyframe.get("x")) - destination[0]) / texture_w - 0.5
    local_v = 0.5 - (as_float(keyframe.get("y")) - destination[1]) / texture_h
    matrix = layer_model_matrix(plane, texture_w, texture_h)
    return _project_points(
        frame, [matrix @ np.array([local_u, local_v, 0.0, 1.0], dtype=np.float32)]
    )[0]


def _plane_pixels_per_scene(frame: SceneFrame, plane: SceneLayer) -> float:
    """Screen px per scene px for a plane under the frame camera (pinhole)."""
    camera = frame.camera
    depth = max(camera.position.z - plane.transform.position.z, 1e-3)
    focal_px = (camera.focal_length / 36.0) * frame.output_size[1]
    return plane.transform.scale.x * focal_px / depth


def _interaction_context(frame: SceneFrame) -> InteractionFrameContext:
    """What the orchestrator hands the capability on the fixed call site."""
    return InteractionFrameContext(
        output_size=_SCENE.output_size,
        scene_size=_SCENE.canvas_size,
        scene_origin=_SCENE.scene_origin,
        document_rect=_SCENE.runtime_document_rect,
        texture_dir=_SCENE.scene_tex_dir,
        layer_images=_SCENE.layer_images,
        manifest_layers=_SCENE.manifest_layers,
        animator_layers=_SCENE.animator_layers,
        screen_transform=_SCENE.screen_transform,
        canvas_mapping=_SCENE.mapping,
        camera_state=frame.camera,
        frame_planes={layer.layer_id: layer for layer in frame.layers},
    )


def _rendered_overlay(frame: SceneFrame) -> Image.Image:
    path = CapabilitiesInteractionUI().generate_interaction_ui(
        _interaction_context(frame), frame.frame_index
    )
    overlay = peek_texture(str(path))
    assert overlay is not None
    return overlay.convert("RGBA")


def _bbox_center(bbox: tuple[int, int, int, int]) -> tuple[float, float]:
    return (bbox[0] + bbox[2]) / 2.0, (bbox[1] + bbox[3]) / 2.0


def _pointer_tip(overlay: Image.Image) -> tuple[float, float]:
    """Arrow-tip position of the painted pointer glyph.

    The 96px tile's alpha>128 mask starts at (4,5) inside the sprite; the
    non-zero alpha bbox starts at (1,1), so tip = bbox_min + (3,4).
    """
    bbox = overlay.getchannel("A").getbbox()
    assert bbox is not None, "pointer glyph missing from overlay"
    return bbox[0] + 3.0, bbox[1] + 4.0


def _clamped_pointer_point(point: tuple[float, float]) -> tuple[float, float]:
    """Recorded point after the whole-glyph document-hole clamp.

    dest = tip - hotspot is clamped so the 96px sprite fits inside the hole;
    the pointer clamps ALONG its path — the recorded position is never
    replaced by an artwork centroid.
    """
    left, top, right, bottom = DOC_RECT
    dest_x = max(float(left), min(point[0] - POINTER_HOTSPOT[0], right - POINTER_SIZE))
    dest_y = max(float(top), min(point[1] - POINTER_HOTSPOT[1], bottom - POINTER_SIZE))
    return dest_x + POINTER_HOTSPOT[0], dest_y + POINTER_HOTSPOT[1]


# ── Drag-phase position gates (t_3e6d8eee: RECORDED path, not centroid) ────
@pytest.mark.parametrize("frame_index", DRAG_FRAMES)
def test_drag_cursor_rides_recorded_keyframe_path(frame_index: int) -> None:
    """f215..310: pointer tip within 40 px of the camera-projected RECORDED
    keyframe point (hole-clamped) — the grip the Animator manifest captured."""
    frame = _FRAMES[frame_index]
    expected = _clamped_pointer_point(_expected_pointer_point(frame))
    tip = _pointer_tip(_rendered_overlay(frame))
    assert abs(tip[0] - expected[0]) <= TOLERANCE_PX, (
        f"f{frame_index}: cursor tip {tip} vs projected recorded point {expected}"
    )
    assert abs(tip[1] - expected[1]) <= TOLERANCE_PX, (
        f"f{frame_index}: cursor tip {tip} vs projected recorded point {expected}"
    )
    assert tip[1] < LAYERS_PANEL_TOP, (
        f"f{frame_index}: cursor parked in the Layers-panel band {tip}"
    )


@pytest.mark.parametrize("frame_index", DRAG_FRAMES)
def test_drag_cursor_not_parked_on_artwork_centroid(frame_index: int) -> None:
    """The superseded centroid gate painted the tip on the visible-artwork
    center. Wherever the recording diverges from that center by more than
    the tolerance, the tip must sit on the RECORDING — its distance to the
    centroid shrinks by the divergence, never collapses to ~0."""
    frame = _FRAMES[frame_index]
    expected = _clamped_pointer_point(_expected_pointer_point(frame))
    centroid = _visible_art_center(frame)
    assert centroid is not None
    tip = _pointer_tip(_rendered_overlay(frame))
    divergence = math.hypot(expected[0] - centroid[0], expected[1] - centroid[1])
    if divergence < TOLERANCE_PX:
        pytest.skip("recording coincides with centroid on this frame")
    tip_to_centroid = math.hypot(tip[0] - centroid[0], tip[1] - centroid[1])
    assert tip_to_centroid > divergence - TOLERANCE_PX, (
        f"f{frame_index}: tip {tip} parked on artwork centroid {centroid} "
        f"(divergence {divergence:.0f} px)"
    )


def test_drag_cursor_x_tracks_recorded_grip_side() -> None:
    """The recording grabbed the hoodie at x=779 — its bounds center x — so
    the projected tip x stays at the plane-center column (~540) through the
    drag, while y rides the recorded 2548→819 sweep, not a static center."""
    tips = [
        _pointer_tip(_rendered_overlay(_FRAMES[f])) for f in DRAG_FRAMES
    ]
    ys = [t[1] for t in tips]
    assert max(ys) - min(ys) > 100.0, (
        f"cursor y must ride the recorded drag sweep: {tips}"
    )
    for frame_index, tip in zip(DRAG_FRAMES, tips, strict=True):
        expected = _clamped_pointer_point(_expected_pointer_point(_FRAMES[frame_index]))
        assert abs(tip[0] - expected[0]) <= TOLERANCE_PX


def test_drag_cursor_not_parked_in_chrome_band() -> None:
    """The historical bug painted the cursor at a frozen row y~1840 (Layers
    panel) for every drag frame; the fix moves it per-frame with the recorded
    path and keeps every sample inside the document hole."""
    positions: list[tuple[float, float]] = []
    for frame_index in DRAG_FRAMES:
        frame = _FRAMES[frame_index]
        bbox = _rendered_overlay(frame).getchannel("A").getbbox()
        assert bbox is not None, f"f{frame_index}: cursor missing"
        center = _bbox_center(bbox)
        positions.append(center)
        assert center[1] < LAYERS_PANEL_TOP, (
            f"f{frame_index}: cursor center {center} in chrome band"
        )
    ys = [p[1] for p in positions]
    assert max(ys) - min(ys) > 18, (
        f"cursor frozen at one row across the drag: {positions}"
    )


# ── Brush-phase position gates ──────────────────────────────────────────────
@pytest.mark.parametrize("frame_index", BRUSH_FRAMES)
def test_brush_ring_rides_projected_reveal_edge(frame_index: int) -> None:
    """Ring center == camera-projected reveal frontier (±40px) and inside the
    artwork's projected column (±60px). Off-frame frontier ⇒ ring leaves."""
    frame = _FRAMES[frame_index]
    expected = _expected_brush_point(frame)
    bbox = _rendered_overlay(frame).getchannel("A").getbbox()
    width, height = _SCENE.output_size
    on_canvas = (
        20.0 <= expected[0] <= width - 20.0 and 20.0 <= expected[1] <= height - 20.0
    )
    if not on_canvas:
        assert bbox is None, (
            f"f{frame_index}: artwork frontier off-frame at {expected} but ring "
            f"still painted at {bbox} — it must move WITH the artwork"
        )
        return
    assert bbox is not None, f"f{frame_index}: ring vanished while artwork on-frame"
    cx, cy = _bbox_center(bbox)
    assert abs(cx - expected[0]) <= TOLERANCE_PX, (
        f"f{frame_index}: ring x {cx} vs projected frontier {expected}"
    )
    assert abs(cy - expected[1]) <= TOLERANCE_PX, (
        f"f{frame_index}: ring y {cy} vs projected frontier {expected}"
    )
    plane, _ = _active_animated_layer(frame)
    x0, _, x1, _ = _plane_screen_bbox(frame, plane)
    assert x0 - 60.0 <= cx <= x1 + 60.0, (
        f"f{frame_index}: ring x {cx} outside artwork column {x0:.0f}..{x1:.0f}"
    )


def test_brush_ring_y_inside_document_hole_when_visible() -> None:
    """PM gate: every visible brush ring center stays in the document hole."""
    for frame_index in BRUSH_FRAMES:
        frame = _FRAMES[frame_index]
        expected = _expected_brush_point(frame)
        if not 20.0 <= expected[1] <= _SCENE.output_size[1] - 20.0:
            continue
        bbox = _rendered_overlay(frame).getchannel("A").getbbox()
        if bbox is None:
            continue
        _, cy = _bbox_center(bbox)
        assert DOC_RECT[1] - 60 <= cy <= DOC_RECT[3] + 60, (
            f"f{frame_index}: ring y {cy} outside document hole {DOC_RECT}"
        )


def test_brush_ring_moves_with_artwork_across_camera_pan() -> None:
    """f90→f119: the camera pans layer_0_1 fully off-frame left. The static
    mapping pinned the ring at x~194..283 for every brush frame — the bug."""
    bbox_90 = _rendered_overlay(_FRAMES[90]).getchannel("A").getbbox()
    expected_90 = _expected_brush_point(_FRAMES[90])
    assert bbox_90 is not None
    assert abs(_bbox_center(bbox_90)[0] - expected_90[0]) <= TOLERANCE_PX
    expected_119 = _expected_brush_point(_FRAMES[119])
    assert expected_119[0] < 0, "artwork frontier panned off-frame left by f119"
    bbox_119 = _rendered_overlay(_FRAMES[119]).getchannel("A").getbbox()
    assert bbox_119 is None, (
        f"ring still painted at {bbox_119} while its artwork left the frame"
    )


def test_brush_ring_x_tracks_artwork_column() -> None:
    """PM gate: ring center within 60 px of its artwork column's projected
    center while the camera pans — artwork moves, ring moves with it."""
    samples: list[tuple[float, float]] = []
    for frame_index in BRUSH_FRAMES:
        frame = _FRAMES[frame_index]
        expected = _expected_brush_point(frame)
        bbox = _rendered_overlay(frame).getchannel("A").getbbox()
        if bbox is None:
            continue
        plane, _ = _active_animated_layer(frame)
        x0, _, x1, _ = _plane_screen_bbox(frame, plane)
        samples.append((_bbox_center(bbox)[0], (x0 + x1) / 2.0))
        assert abs(expected[0] - (x0 + x1) / 2.0) <= (x1 - x0) / 2.0 + 60.0
    assert len(samples) >= 2, f"need rings on brush frames, got {[s for s in samples]}"
    deltas = [abs(ring - column) for ring, column in samples]
    assert max(deltas) <= 60.0, (
        f"ring must ride its artwork column: rings {[s[0] for s in samples]}, "
        f"columns {[round(s[1]) for s in samples]}"
    )


# ── Z-order gates ───────────────────────────────────────────────────────────
def test_interaction_plane_renders_above_chrome_in_depth_and_order() -> None:
    """Interaction plane nearer the camera AND drawn after the chrome plane."""
    for frame_index in GATE_FRAMES:
        frame = _FRAMES[frame_index]
        ids = [layer.layer_id for layer in frame.layers]
        assert ids.index("interaction-overlay") > ids.index("photoshop-ui")
        by_id = {layer.layer_id: layer for layer in frame.layers}
        # Camera looks down -Z from +Z, so a LARGER z is CLOSER to the lens.
        assert by_id["interaction-overlay"].transform.position.z > by_id[
            "photoshop-ui"
        ].transform.position.z
        assert frame.camera.position.z > by_id[
            "interaction-overlay"
        ].transform.position.z


def test_cursor_pixels_composite_above_artwork() -> None:
    """f215: the software-render diff shows the cursor cluster ON TOP of the
    composited frame at the hole-clamped recorded-pointer position."""
    frame = _FRAMES[215]
    with_overlay = np.asarray(
        render_scene_software(frame).convert("RGB"), dtype=np.int16
    )
    stripped = replace(
        frame,
        layers=tuple(
            layer
            for layer in frame.layers
            if layer.layer_id != "interaction-overlay"
        ),
    )
    without = np.asarray(
        render_scene_software(stripped).convert("RGB"), dtype=np.int16
    )
    diff = np.abs(with_overlay - without).sum(axis=2)
    ys, xs = np.nonzero(diff > 60)
    assert len(xs) > 300, "cursor must paint a visible cluster in the composited frame"
    expected = _clamped_pointer_point(_expected_pointer_point(frame))
    cx = (int(xs.min()) + int(xs.max())) / 2.0
    cy = (int(ys.min()) + int(ys.max())) / 2.0
    # Cluster center = tip + half the ~55px opaque glyph extent; allow tip at ±40.
    assert abs(cx - expected[0]) <= TOLERANCE_PX + 50, f"cluster {cx},{cy} vs {expected}"
    assert abs(cy - expected[1]) <= TOLERANCE_PX + 50, f"cluster {cx},{cy} vs {expected}"
    assert DOC_RECT[1] <= cy <= DOC_RECT[3], f"cluster y {cy} outside document hole"


# ── t_c5460d01 compatibility: legacy static path stays alive ────────────────
def test_legacy_context_without_camera_keeps_static_path() -> None:
    """Contexts without camera_state (debug CLI, benches) keep the static
    ScreenSpaceTransform mapping and remain visible (t_c5460d01 preserved)."""
    legacy = replace(
        _interaction_context(_FRAMES[60]), camera_state=None, frame_planes=None
    )
    path = CapabilitiesInteractionUI().generate_interaction_ui(legacy, 60)
    overlay = peek_texture(str(path))
    assert overlay is not None
    assert overlay.convert("RGBA").getchannel("A").getbbox() is not None


def test_legacy_context_drag_frame_static_pointer_at_recorded_point() -> None:
    """Static path (no camera planes) still anchors the arrow TIP on the
    recorded keyframe point mapped through the legacy transform — the
    destination-moved bounds center equals the keyframe exactly (delta
    contract), so the tip must not sit at a sprite-corner offset."""
    frame = _FRAMES[280]
    legacy = replace(
        _interaction_context(frame), camera_state=None, frame_planes=None
    )
    path = CapabilitiesInteractionUI().generate_interaction_ui(legacy, 280)
    texture = peek_texture(str(path))
    assert texture is not None
    overlay = texture.convert("RGBA")
    tip = _pointer_tip(overlay)
    transform = _SCENE.screen_transform
    assert transform is not None
    expected = transform.native_to_output((779.0, 865.5537291414746))
    assert abs(tip[0] - expected[0]) <= TOLERANCE_PX, (
        f"legacy drag tip {tip} vs recorded point mapped {expected}"
    )
    assert abs(tip[1] - expected[1]) <= TOLERANCE_PX, (
        f"legacy drag tip {tip} vs recorded point mapped {expected}"
    )
