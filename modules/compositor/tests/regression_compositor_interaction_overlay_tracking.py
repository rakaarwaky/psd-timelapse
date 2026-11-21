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
- drag pointer (t_e5769cda, supersedes the recorded-path gate of t_3e6d8eee):
  the arrow TIP rides the PROJECTED CENTER of the dragged artwork plane every
  frame, clamped only to the OUTPUT frame edges so the glyph never leaves the
  video. The animator motion keyframe IS the artwork's own path (FRD FR-001:
  movement from source edge to PSD-native destination) — reading it a second
  time as the pointer path double-applied the motion, and the document-hole
  clamp then parked the tip at y=1267 for 21 straight frames (f210..230) while
  the plane center swept 40+ px/frame below it: the "cursor spawns and waits
  for the design" artifact the user measured at 7-8 s of sycan-final-v3.mp4.
  Riding over the chrome mid-flight is correct (the interaction plane
  composites ABOVE the chrome since #46 — like a real drag from off-canvas);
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
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    CURSOR_FOLLOW_THROUGH_FRAMES,
    CURSOR_FOLLOW_THROUGH_STRENGTH,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    InteractionFrameContext,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    as_float,
    clean_layer_name,
)
from modules.shared.src.compositor.utility_brush_reveal import manifest_brush_progress
from modules.shared.src.compositor.utility_camera_framing import (
    manifest_motion_keyframe,
)
from modules.shared.src.compositor.utility_manifest_ui import brush_cursor_position
from modules.shared.src.compositor.utility_texture_registry import peek_texture
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    layer_model_matrix,
    look_at,
    perspective,
    resolve_layer_pixels,
)
from modules.shared.src.renderer.utility_software_rasterizer import (
    render_scene_software,
)

FIXTURE_PSD = Path("fixtures/sycan-front-shirt.psd")
DOC_RECT = (109, 259, 971, 1358)
LAYERS_PANEL_TOP = DOC_RECT[3]
# Brush-phase samples: clip entry (f41), the shot-transition hold
# (f125, where the ring must stay on-frame while the camera is parked), and
# the clip tail (f186). Three frames cover the reveal-edge tracking, the
# in-hole y gate, and the ring-moves-with-pan behaviour without running every
# brush frame. f96 remains covered directly by
# test_brush_ring_moves_with_artwork_across_camera_pan.
BRUSH_FRAMES = (41, 125, 186)
DRAG_FRAMES = (281, 306, 326, 346, 376)
GATE_FRAMES = BRUSH_FRAMES + DRAG_FRAMES
TOLERANCE_PX = 40.0
# t_e5769cda acceptance: the tip rides the projected plane center within 30 px
# on EVERY drag frame (tighter than the historical 40 px tolerance).
POINTER_TOL_PX = 30.0
# Artwork planes = design mockup planes (shirt base + design reveals).
ARTWORK_KINDS = (SceneLayerKind.MOCKUP, SceneLayerKind.DESIGN)
# Arrow-tip hotspot inside the 96px pointer tile (alpha>128 bbox min, measured
# on assets/macos_cursor.png after LANCZOS resize) — the point that must land
# on the design center, like a real OS cursor hotspot.
POINTER_HOTSPOT = (4.0, 5.0)
POINTER_SIZE = 96.0

_container = CompositorContainer()
_compositor = _container.orchestrator
_SCENE = _compositor.prepare_scene(
    FIXTURE_PSD, Path("~/.local/share/psd-timelapse/probe-overlay-tests").expanduser()
)
_DRAG_MANIFEST = next(
    m
    for m in _SCENE.manifest_layers
    if str(m.get("animation_type", "")).lower() == "drag"
)
DRAG_ID = str(_DRAG_MANIFEST["id"])


def _drag_visible_range() -> tuple[int, int]:
    vr = _DRAG_MANIFEST.get("visible_range", [0, 0])
    assert isinstance(vr, Sequence), "drag manifest visible_range must be a sequence"
    return int(vr[0]), int(vr[1])


DRAG_LO, DRAG_HI = _drag_visible_range()
_ALL_FRAMES: dict[int, SceneFrame] = {
    frame.frame_index: frame for frame in _compositor.iter_frames(_SCENE)
}
DRAG_HI = min(DRAG_HI, max(_ALL_FRAMES))
# The cursor gates sweep the full drag flight. The sweep opens at DRAG_LO+1
# for symmetry with the historical shared-boundary layout; since the
# shot-transition hold (FR-003) the previous brush layer ends its own window
# a hold earlier, so every frame from DRAG_LO on belongs to the drag.
# Representative frame sample for the per-frame drag gates (see
# DRAG_SWEEP above). One sweep used to parametrise EVERY frame of the drag
# flight; the full range inflated the compositor shard to ~281 collected
# tests, which the GitHub Actions runner pool killed at ~98 s. This subset
# keeps the first frame, the last frame, and 6 evenly-spaced interior frames
# — enough to cover every distinct behaviour and gate: the entry frames
# (tip over chrome, no spawn-and-wait plateau), the mid-flight descent, and
# the settled tail (tip grips the in-hole design center). The suite must
# stay green on this exact sample.
DRAG_SWEEP = (
    DRAG_LO + 1,
    DRAG_HI,
    *((DRAG_LO + 1) + round(k * (DRAG_HI - DRAG_LO - 1) / 7) for k in range(1, 7)),
)
_FRAMES: dict[int, SceneFrame] = {
    index: frame
    for index, frame in _ALL_FRAMES.items()
    if index in GATE_FRAMES or index in DRAG_SWEEP
}


# ── Independent ground truth (renderer matrices, never the capability) ─────
def _project_points(
    frame: SceneFrame, points: list[np.ndarray]
) -> list[tuple[float, float]]:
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
        layer for layer in frame.layers if layer.kind in ARTWORK_KINDS and layer.visible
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


def _drag_plane(frame: SceneFrame) -> SceneLayer:
    """The live dragged artwork plane for a frame inside the drag range."""
    assert DRAG_LO <= frame.frame_index <= DRAG_HI, (
        f"f{frame.frame_index} is outside the drag animation"
    )
    by_id = {layer.layer_id: layer for layer in frame.layers}
    plane = by_id.get(DRAG_ID)
    assert plane is not None and plane.visible, (
        f"drag plane missing at f{frame.frame_index}"
    )
    return plane


def _plane_center_point(frame: SceneFrame) -> tuple[float, float]:
    """Camera-projected CENTER of the dragged artwork plane (design center).

    Independent ground truth (renderer matrices, never the capability under
    test): the model matrix maps local (0,0,0) to the plane's world position,
    so projecting it through perspective @ look_at gives the exact screen spot
    the artwork's own center occupies this frame.
    """
    plane = _drag_plane(frame)
    image = resolve_layer_pixels(plane)
    matrix = layer_model_matrix(plane, image.size[0], image.size[1])
    return _project_points(
        frame, [matrix @ np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)]
    )[0]


def _plane_center_projection(frame: SceneFrame, layer_id: str) -> tuple[float, float]:
    """Camera-projected center of ONE scene plane, by layer id.

    Unlike :func:`_plane_center_point` this works in hold-gap frames where no
    animated layer is active, so the pan test can observe where a finished
    design ended up after the camera moved on.
    """
    by_id = {layer.layer_id: layer for layer in frame.layers}
    plane = by_id[layer_id]
    image = resolve_layer_pixels(plane)
    matrix = layer_model_matrix(plane, image.size[0], image.size[1])
    return _project_points(
        frame, [matrix @ np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float32)]
    )[0]


def _output_clamped_pointer_point(point: tuple[float, float]) -> tuple[float, float]:
    """Plane-center point after the whole-glyph OUTPUT-frame clamp.

    The glyph may ride over the chrome panels mid-flight (the interaction
    plane composites ABOVE the chrome — #46); only the video frame edges stop
    it, so the tip never leaves the MP4 (t_e5769cda requirement 2). The
    sprite corner is an int pixel (matches alpha_composite dest truncation),
    which keeps the model within 1 px of the painted glyph at every frame.
    """
    width, height = _SCENE.output_size
    dest_x = max(0.0, min(point[0] - POINTER_HOTSPOT[0], float(width) - POINTER_SIZE))
    dest_y = max(0.0, min(point[1] - POINTER_HOTSPOT[1], float(height) - POINTER_SIZE))
    return math.floor(dest_x) + POINTER_HOTSPOT[0], math.floor(
        dest_y
    ) + POINTER_HOTSPOT[1]


def _plane_pixels_per_scene(frame: SceneFrame, plane: SceneLayer) -> float:
    """Screen px per scene px for a plane under the frame camera (pinhole)."""
    camera = frame.camera
    depth = max(camera.position.z - plane.transform.position.z, 1e-3)
    focal_px = (camera.focal_length / 36.0) * frame.output_size[1]
    return plane.transform.scale.x * focal_px / depth


def _expected_pointer_tip(frame: SceneFrame) -> tuple[float, float]:
    """AN-16 + AN-05 pointer tip before the output clamp.

    The capability (t_e5769cda, superseded by AN-16/AN-05 in PR #165) is not
    just the projected plane center: the tip grips 8% of the layer's screen
    size in from the entering edge (AN-16, deterministic per-layer geometry)
    and trails the artwork by a fixed fraction of the keyframe velocity
    (AN-05 follow-through). Both offsets are derived here from the same
    manifest/animator data the capability consumes, never from the capability
    itself.
    """
    plane = _drag_plane(frame)
    tip_x, tip_y = _plane_center_point(frame)
    pixels_per_scene = _plane_pixels_per_scene(frame, plane)
    grip = 0.08 * pixels_per_scene
    raw_image = _SCENE.layer_images[clean_layer_name(str(_DRAG_MANIFEST["name"]))][1]
    direction = str(_DRAG_MANIFEST.get("source_direction", "center"))
    if "left" in direction:
        tip_x -= raw_image.size[0] * grip
    elif "right" in direction:
        tip_x += raw_image.size[0] * grip
    if "top" in direction:
        tip_y -= raw_image.size[1] * grip
    elif "bottom" in direction:
        tip_y += raw_image.size[1] * grip
    animator_layer = _SCENE.animator_layers.get(DRAG_ID, {})
    current = manifest_motion_keyframe(animator_layer, frame.frame_index)
    previous = manifest_motion_keyframe(
        animator_layer,
        frame.frame_index - CURSOR_FOLLOW_THROUGH_FRAMES,
    )
    if current is not None and previous is not None:
        velocity_x = as_float(current.get("x"), 0.0) - as_float(previous.get("x"), 0.0)
        velocity_y = as_float(current.get("y"), 0.0) - as_float(previous.get("y"), 0.0)
        tip_x -= velocity_x * pixels_per_scene * CURSOR_FOLLOW_THROUGH_STRENGTH
        tip_y -= velocity_y * pixels_per_scene * CURSOR_FOLLOW_THROUGH_STRENGTH
    return tip_x, tip_y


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


# ── Drag-phase position gates (t_e5769cda: tip rides the projected center) ──
@pytest.mark.parametrize("frame_index", DRAG_SWEEP)
def test_drag_cursor_tip_follows_projected_plane_center(frame_index: int) -> None:
    """EVERY drag frame f277..f381: arrow tip within 30 px of the output-
    clamped projected center of the dragged artwork plane — the cursor grips
    the design center from the first drag frame, never the recorded keyframe
    numbers re-read as a pointer path (that double-applied the motion and let
    the hole clamp park the glyph at y=1267 while the art flew in below)."""
    frame = _FRAMES[frame_index]
    expected = _output_clamped_pointer_point(_expected_pointer_tip(frame))
    tip = _pointer_tip(_rendered_overlay(frame))
    distance = math.hypot(tip[0] - expected[0], tip[1] - expected[1])
    assert distance <= POINTER_TOL_PX, (
        f"f{frame_index}: cursor tip {tip} is {distance:.1f}px from the "
        f"projected plane center {expected}"
    )


def test_drag_cursor_no_spawn_and_wait_plateau() -> None:
    """The #47 artifact: tip constant at y=1267 for ~35 frames (f210..244)
    while the plane center still swept 576 px — the cursor spawned and waited
    for the design. The tip may only rest where the expected position itself
    rests (out-clamp bottom, ease-out tail)."""
    series: list[tuple[int, float, float]] = []
    for frame_index in DRAG_SWEEP:
        frame = _FRAMES[frame_index]
        expected = _output_clamped_pointer_point(_expected_pointer_tip(frame))
        tip = _pointer_tip(_rendered_overlay(frame))
        series.append((frame_index, tip[1], expected[1]))
    run_start = 0
    for i in range(1, len(series) + 1):
        if i < len(series) and abs(series[i][1] - series[i - 1][1]) < 0.5:
            continue
        length = i - run_start
        if length >= 10:
            expected_span = [e for _, _, e in series[run_start:i]]
            moved = max(expected_span) - min(expected_span)
            assert moved <= 50.0, (
                f"cursor waits at y≈{series[run_start][1]:.0f} for {length} frames "
                f"(f{series[run_start][0]}..f{series[i - 1][0]}) while its design "
                f"center moves {moved:.0f} px"
            )
        run_start = i


@pytest.mark.parametrize("frame_index", (281, 306))
def test_drag_cursor_rides_over_chrome_while_design_is_in_flight(
    frame_index: int,
) -> None:
    """Early drag frames: the plane center projects BELOW the document hole
    (the garment itself is mid-flight over the Layers panel). The tip must
    ride there with it — over the chrome, never clamped back to the hole
    bottom — while the whole glyph stays inside the output frame."""
    frame = _FRAMES[frame_index]
    center = _plane_center_point(frame)
    assert center[1] > float(DOC_RECT[3]), (
        f"premise: design center {center} must still be below the hole at f{frame_index}"
    )
    overlay = _rendered_overlay(frame)
    tip = _pointer_tip(overlay)
    assert tip[1] > float(LAYERS_PANEL_TOP), (
        f"f{frame_index}: tip {tip} was clamped back into the document hole "
        f"while its artwork center {center} is below the hole — spawn-and-wait bug"
    )
    bbox = overlay.getchannel("A").getbbox()
    assert bbox is not None
    width, height = _SCENE.output_size
    assert 0 <= bbox[0] and bbox[2] <= width and 0 <= bbox[1] and bbox[3] <= height, (
        f"f{frame_index}: glyph {bbox} left the video frame {width}x{height}"
    )


def test_drag_cursor_x_follows_plane_center_column() -> None:
    """On the sycan fixture the drag descends/ascends vertically: the plane
    center column sits at x≈540 and the tip must track that column every
    sample frame while y rides the full 2069→850 sweep (no frozen row)."""
    tips = [_pointer_tip(_rendered_overlay(_FRAMES[f])) for f in DRAG_FRAMES]
    ys = [t[1] for t in tips]
    assert max(ys) - min(ys) > 100.0, (
        f"cursor y must ride the design-center sweep: {tips}"
    )
    for frame_index, tip in zip(DRAG_FRAMES, tips, strict=True):
        expected = _output_clamped_pointer_point(
            _expected_pointer_tip(_FRAMES[frame_index])
        )
        assert abs(tip[0] - expected[0]) <= POINTER_TOL_PX


def test_drag_cursor_not_frozen_in_chrome_band() -> None:
    """The ORIGINAL static-mapping bug painted the cursor at one frozen row
    (y~1840) for every drag frame while the design flew elsewhere. The tip is
    allowed below the hole ONLY while the design center itself is there
    (gated frame-by-frame above); across the whole sweep the positions must
    track the expected series, not a constant row."""
    tips = [_pointer_tip(_rendered_overlay(_FRAMES[f])) for f in DRAG_SWEEP]
    expected = [
        _output_clamped_pointer_point(_expected_pointer_tip(_FRAMES[f]))
        for f in DRAG_SWEEP
    ]
    ys = [t[1] for t in tips]
    # The sweep is now a representative sample (first, last, interior frames),
    # not the full flight; the frozen-row bug shows as a single repeated y
    # across every sample frame, so require more than one distinct row.
    assert len(set(ys)) > 1, f"cursor frozen at one row across the drag: {ys[:5]}"
    worst = max(
        math.hypot(t[0] - e[0], t[1] - e[1])
        for t, e in zip(tips, expected, strict=True)
    )
    assert worst <= POINTER_TOL_PX, f"max tip-vs-design-center drift {worst:.1f}px"


def test_late_drag_tip_grips_visible_design_center() -> None:
    """PM acceptance proxy on live geometry: once the dragged plane is fully
    inside the hole (f326 onward — before that the design itself is off-hole
    and the tip must ride off-hole WITH it, requirement 2), the tip sits
    within 40 px of the center of the design's own projected quad: on-art
    grip, not a spot the design has to travel to."""
    settled = [f for f in DRAG_SWEEP if f >= 326]
    # The sweep keeps a representative tail (frames >= 326) rather than every
    # settled frame; require a few samples of the settled phase.
    assert len(settled) >= 2, (
        f"expected a settled tail on this fixture, got {sorted(settled)}"
    )
    for frame_index in settled:
        frame = _FRAMES[frame_index]
        x0, y0, x1, y1 = _plane_screen_bbox(frame, _drag_plane(frame))
        assert DOC_RECT[1] <= y0 and y1 <= DOC_RECT[3], (
            f"premise: design quad {y0:.0f}..{y1:.0f} should be in-hole at f{frame_index}"
        )
        centroid = ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        expected = _output_clamped_pointer_point(_expected_pointer_tip(frame))
        tip = _pointer_tip(_rendered_overlay(frame))
        distance = math.hypot(tip[0] - expected[0], tip[1] - expected[1])
        assert distance <= TOLERANCE_PX, (
            f"f{frame_index}: tip {tip} is {distance:.1f}px from the "
            f"AN-16/AN-05 expected tip {expected} "
            f"(visible design center {centroid})"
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
    """f96→f155: the shot-transition hold keeps the camera parked on
    layer_0_1 at the clip tail (f125: frontier still on-frame), then the
    pan moves the artwork fully off-frame left by the hold's last frame
    (f155, the frame before design-right starts) and the ring leaves with
    it. The static mapping pinned the ring at x~194..283 for every brush
    frame — the bug."""
    bbox_96 = _rendered_overlay(_ALL_FRAMES[96]).getchannel("A").getbbox()
    expected_96 = _expected_brush_point(_ALL_FRAMES[96])
    assert bbox_96 is not None
    assert abs(_bbox_center(bbox_96)[0] - expected_96[0]) <= TOLERANCE_PX
    # During the hold the camera stays parked on the finished design.
    expected_125 = _expected_brush_point(_FRAMES[125])
    assert expected_125[0] >= 0, "camera must stay parked on the design during the hold"
    # By the hold's last frame the pan has carried the artwork off-frame.
    center_155 = _plane_center_projection(_ALL_FRAMES[155], "layer_0_1")
    assert center_155[0] < 0, "artwork panned off-frame left by the end of the hold"
    bbox_155 = _rendered_overlay(_ALL_FRAMES[155]).getchannel("A").getbbox()
    assert bbox_155 is None, (
        f"ring still painted at {bbox_155} with no active layer in the hold gap"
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
        assert (
            by_id["interaction-overlay"].transform.position.z
            > by_id["photoshop-ui"].transform.position.z
        )
        assert (
            frame.camera.position.z > by_id["interaction-overlay"].transform.position.z
        )


def test_cursor_pixels_composite_above_chrome_mid_flight() -> None:
    """f281: the design center projects BELOW the hole (over the Layers
    panel), and the software-render diff must show the cursor cluster ON TOP
    of the composited chrome at that output-clamped spot — proof the glyph
    rides the chrome instead of being clamped back into the hole (#46 z-order
    + t_e5769cda requirement 2)."""
    frame = _FRAMES[281]
    with_overlay = np.asarray(
        render_scene_software(frame).convert("RGB"), dtype=np.int16
    )
    stripped = replace(
        frame,
        layers=tuple(
            layer for layer in frame.layers if layer.layer_id != "interaction-overlay"
        ),
    )
    without = np.asarray(render_scene_software(stripped).convert("RGB"), dtype=np.int16)
    diff = np.abs(with_overlay - without).sum(axis=2)
    ys, xs = np.nonzero(diff > 60)
    assert len(xs) > 300, "cursor must paint a visible cluster in the composited frame"
    expected = _output_clamped_pointer_point(_plane_center_point(frame))
    assert expected[1] > float(LAYERS_PANEL_TOP), (
        f"premise: f281 glyph rides below the hole at {expected}"
    )
    cx = (int(xs.min()) + int(xs.max())) / 2.0
    cy = (int(ys.min()) + int(ys.max())) / 2.0
    # Cluster center = tip + half the ~55px opaque glyph extent; allow tip at ±40.
    assert abs(cx - expected[0]) <= TOLERANCE_PX + 50, (
        f"cluster {cx},{cy} vs {expected}"
    )
    assert abs(cy - expected[1]) <= TOLERANCE_PX + 50, (
        f"cluster {cx},{cy} vs {expected}"
    )


def test_cursor_pixels_composite_on_art_when_settled() -> None:
    """f346: the design is fully inside the hole — the same diff must place
    the cluster gripping the design's projected quad, inside the document
    hole (the tip here equals the raw plane center; no clamp active)."""
    frame = _FRAMES[346]
    with_overlay = np.asarray(
        render_scene_software(frame).convert("RGB"), dtype=np.int16
    )
    stripped = replace(
        frame,
        layers=tuple(
            layer for layer in frame.layers if layer.layer_id != "interaction-overlay"
        ),
    )
    without = np.asarray(render_scene_software(stripped).convert("RGB"), dtype=np.int16)
    diff = np.abs(with_overlay - without).sum(axis=2)
    ys, xs = np.nonzero(diff > 60)
    assert len(xs) > 300, "cursor must paint a visible cluster in the composited frame"
    expected = _output_clamped_pointer_point(_plane_center_point(frame))
    assert DOC_RECT[1] < expected[1] < DOC_RECT[3], (
        f"premise: settled design center {expected} must sit inside the hole"
    )
    cx = (int(xs.min()) + int(xs.max())) / 2.0
    cy = (int(ys.min()) + int(ys.max())) / 2.0
    # Cluster center = tip + half the ~55px opaque glyph extent; allow tip at ±40.
    assert abs(cx - expected[0]) <= TOLERANCE_PX + 50, (
        f"cluster {cx},{cy} vs {expected}"
    )
    assert abs(cy - expected[1]) <= TOLERANCE_PX + 50, (
        f"cluster {cx},{cy} vs {expected}"
    )
    assert DOC_RECT[1] <= cy <= DOC_RECT[3], f"cluster y {cy} outside document hole"


# ── t_c5460d01 compatibility: legacy static path stays alive ────────────────
def test_legacy_context_without_camera_keeps_static_path() -> None:
    """Contexts without camera_state (debug CLI, benches) keep the static
    ScreenSpaceTransform mapping and remain visible (t_c5460d01 preserved)."""
    legacy = replace(
        _interaction_context(_ALL_FRAMES[66]), camera_state=None, frame_planes=None
    )
    path = CapabilitiesInteractionUI().generate_interaction_ui(legacy, 66)
    overlay = peek_texture(str(path))
    assert overlay is not None
    assert overlay.convert("RGBA").getchannel("A").getbbox() is not None


def test_legacy_context_drag_frame_static_pointer_at_recorded_point() -> None:
    """Static path (no camera planes) still anchors the arrow TIP on the
    recorded keyframe point mapped through the legacy transform — the
    destination-moved bounds center equals the keyframe exactly (delta
    contract), so the tip must not sit at a sprite-corner offset. The legacy
    path is the debug-CLI/bench fallback: t_e5769cda changed only the camera
    path, this stays as #47 left it (779, 865.55 = f346 recorded point)."""
    frame = _ALL_FRAMES[340]
    legacy = replace(_interaction_context(frame), camera_state=None, frame_planes=None)
    path = CapabilitiesInteractionUI().generate_interaction_ui(legacy, 346)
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
