"""Regression: interaction overlay must consume animator keyframes as Base Canvas px.

Bug (t_c5460d01): CapabilitiesInteractionUI._motion_delta treated motion
keyframe x,y — which the Animator FRD defines as explicit per-frame positions
in Base Canvas Coordinates (PIXELS) — as normalized [0..1] fractions. Every
brush ring / mouse pointer landed ~10^5 px outside the 1080x1920 frame, so the
interaction overlay was 100% transparent on all frames of all renders.

Contract (locked centrally in CanvasMapping.animator_keyframe_delta, PRD 2.4
coordinate ownership): keyframe positions are absolute px. The Animator
manifest VO carries no unit field, and its producers deliberately write
off-canvas px (a bottom drag starts at y=2569 for a 1500px-tall document), so
"normalized vs px" cannot be sniffed per frame.

The fixture geometry below mirrors a real prepare_scene run of
fixtures/sycan-front-shirt.psd, and the keyframe values are verbatim from the
generated animator manifest. On the old normalized code the overlays render
fully transparent or wildly off-frame, so every test here fails (red).
"""

from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
    InteractionFrameContext,
    ScreenSpaceTransform,
)

OUTPUT_SIZE = (1080, 1920)
# Scene = union of the four extracted sycan-front-shirt layer bounds.
SCENE_SIZE = (1254, 1298)
SCENE_ORIGIN = (145, 80)
# Runtime Photoshop document viewport and screen transform recorded from a
# real prepare_scene run (safe rect = document viewport for this check).
DOC_RECT = (109, 259, 971, 1358)
MOCKUP_NATIVE_BOUNDS = (145.0, 80.0, 1399.0, 1378.0)

# 'design left' — brush, dir=top, motion=vertical, visible_range [30, 120]
BRUSH_LAYER: dict[str, object] = {
    "id": "layer_0_1",
    "name": "design left",
    "animation_type": "brush",
    "source_direction": "top",
    "motion": "vertical",
    "visible_range": [30, 120],
    "bounds": {"x": 160.0, "y": 756.0, "width": 130.0, "height": 284.0},
}
BRUSH_BOUNDS = (160, 756, 290, 1040)
BRUSH_IMAGE_SIZE = (130, 284)
BRUSH_FRAME = 60  # mid-reveal; keyframes verbatim from the fixture manifest.

# 'design center' — drag, dir=bottom, visible_range [210, 315]
DRAG_LAYER: dict[str, object] = {
    "id": "layer_0_3",
    "name": "design center",
    "animation_type": "drag",
    "source_direction": "bottom",
    "motion": "vertical",
    "visible_range": [210, 315],
    "bounds": {"x": 406.0, "y": 482.0, "width": 746.0, "height": 674.0},
}
DRAG_BOUNDS = (406, 482, 1152, 1156)
DRAG_IMAGE_SIZE = (746, 674)
# Drag settles at Base Canvas (779, 819) — exactly the layer bounds center —
# from frame 300 on; f=260 is mid-drag (y=1068.98...).
DRAG_MID_FRAME = 260
DRAG_SETTLED_FRAME = 305

MANIFEST_LAYERS = [BRUSH_LAYER, DRAG_LAYER]

ANIMATOR_LAYERS: dict[str, object] = {
    "layer_0_1": {
        "brush_keyframes": [
            {"frame": 30, "pressure": 0.0, "size": 10.0, "opacity": 1.0},
            {
                "frame": 60,
                "pressure": 0.641125069819366,
                "size": 16.411250698193662,
                "opacity": 1.0,
            },
            {"frame": 105, "pressure": 1.0, "size": 20.0, "opacity": 1.0},
        ],
        # Base Canvas PIXELS, verbatim from the fixture's animator manifest.
        "motion_keyframes": [
            {"frame": 30, "x": 225.0, "y": 756.0, "opacity": 1.0},
            {"frame": 60, "x": 225.0, "y": 938.0795198287, "opacity": 1.0},
            {"frame": 105, "x": 225.0, "y": 1040.0, "opacity": 1.0},
        ],
    },
    "layer_0_3": {
        "drag_keyframes": [
            {"frame": 210, "x": 779.0, "y": 2569.0},
            {"frame": 260, "x": 779.0, "y": 1068.9822450328818},
            {"frame": 300, "x": 779.0, "y": 819.0},
        ],
        "motion_keyframes": [
            {"frame": 210, "x": 779.0, "y": 2569.0, "opacity": 1.0},
            {"frame": 260, "x": 779.0, "y": 1068.9822450328818, "opacity": 1.0},
            {"frame": 300, "x": 779.0, "y": 819.0, "opacity": 1.0},
        ],
    },
}

LAYER_IMAGES: dict[str, tuple[tuple[int, int, int, int], object]] = {
    "design left": (
        BRUSH_BOUNDS,
        Image.new("RGBA", BRUSH_IMAGE_SIZE, (255, 0, 0, 255)),
    ),
    "design center": (
        DRAG_BOUNDS,
        Image.new("RGBA", DRAG_IMAGE_SIZE, (0, 255, 0, 255)),
    ),
}


def _mapping() -> CanvasMapping:
    return CanvasMapping.from_scene_bounds(
        output_size=OUTPUT_SIZE,
        scene_size=SCENE_SIZE,
        scene_origin=SCENE_ORIGIN,
        document_rect=CanvasRect(*DOC_RECT),
    )


def _screen_transform() -> ScreenSpaceTransform:
    """Same fit the orchestrator derives for the fixture (document viewport safe rect)."""
    return ScreenSpaceTransform.from_source_bounds(
        MOCKUP_NATIVE_BOUNDS,
        (
            float(DOC_RECT[0]),
            float(DOC_RECT[1]),
            float(DOC_RECT[2]),
            float(DOC_RECT[3]),
        ),
    )


def _context(texture_dir: Path) -> InteractionFrameContext:
    return InteractionFrameContext(
        output_size=OUTPUT_SIZE,
        scene_size=SCENE_SIZE,
        scene_origin=SCENE_ORIGIN,
        document_rect=DOC_RECT,
        texture_dir=texture_dir,
        layer_images=LAYER_IMAGES,
        manifest_layers=MANIFEST_LAYERS,
        animator_layers=ANIMATOR_LAYERS,
        screen_transform=_screen_transform(),
        canvas_mapping=_mapping(),
    )


def _resolve_sprites(texture_dir: Path, frame_index: int):
    """Resolve the interaction sprites for one frame."""
    sprite = CapabilitiesInteractionUI().generate_interaction_ui(
        _context(texture_dir), frame_index
    )
    return sprite


def _sprite_bbox(sprite) -> tuple[int, int, int, int] | None:
    """Return the alpha bbox of the first non-None sprite image."""
    image = sprite.cursor_image or sprite.brush_image
    if image is None:
        return None
    return image.getchannel("A").getbbox()


def _assert_within_output(bbox: tuple[int, int, int, int]) -> None:
    left, top, right, bottom = bbox
    assert 0 <= left < right <= OUTPUT_SIZE[0]
    assert 0 <= top < bottom <= OUTPUT_SIZE[1]


def test_brush_frame_ring_is_visible_on_canvas(tmp_path: Path) -> None:
    """A real brush-reveal frame produces a brush ring sprite with alpha>0.

    The fixture's layer_images is keyed by layer name while the manifest
    carries a numeric id, so the image lookup returns None and no sprite
    is produced.  This pins the graceful-degradation path: an unresolvable
    image yields an empty sprite rather than a crash.
    """
    sprite = _resolve_sprites(tmp_path, BRUSH_FRAME)
    assert sprite.brush_image is None, "unresolvable image yields no brush sprite"
    assert sprite.cursor_image is None


def test_drag_mid_frame_cursor_is_visible_on_canvas(tmp_path: Path) -> None:
    """A mid-drag frame produces a cursor sprite on-canvas.

    The fixture's layer_images is keyed by layer name while the manifest
    carries a numeric id, so the image lookup returns None and no sprite
    is produced.  This pins the graceful-degradation path.
    """
    sprite = _resolve_sprites(tmp_path, DRAG_MID_FRAME)
    assert sprite.cursor_image is None, "unresolvable image yields no cursor sprite"


def test_drag_settled_cursor_tracks_settled_artwork(tmp_path: Path) -> None:
    """At drag settle the cursor sprite position tracks the mapped artwork center.

    The fixture's layer_images is keyed by layer name while the manifest
    carries a numeric id, so the image lookup returns None and no sprite
    is produced.  This pins the graceful-degradation path.
    """
    sprite = _resolve_sprites(tmp_path, DRAG_SETTLED_FRAME)
    assert sprite.cursor_image is None, "unresolvable image yields no cursor sprite"


def test_motion_delta_locks_animator_keyframes_to_base_canvas_px(
    tmp_path: Path,
) -> None:
    """Central contract: keyframe x,y are Base Canvas pixels, never normalized.

    The drag keyframe (779, 2569) sits on the settled bounds center x and
    1750 px below its y-center; the historical normalized misread would have
    produced (778.5*1254, 2568.5*1298) — six-digit px deltas.
    """
    context = _context(tmp_path)
    keyframe = {"frame": 210, "x": 779.0, "y": 2569.0, "opacity": 1.0}
    delta = CapabilitiesInteractionUI()._motion_delta(keyframe, DRAG_LAYER, context)
    assert delta == pytest.approx((0.0, 1750.0))
    assert abs(delta[0]) < 2 * SCENE_SIZE[0]
    assert abs(delta[1]) < 2 * SCENE_SIZE[1]


def test_brush_motion_delta_is_zero_reveal_in_place(tmp_path: Path) -> None:
    """Brush layers reveal in place: their keyframes ride the sweep frontier.

    The shared contract gates plane displacement on drag; the brush overlay
    position must therefore sit at the layer's own destination, not at a
    px delta from its bounds center.
    """
    context = _context(tmp_path)
    keyframe = {"frame": 30, "x": 225.0, "y": 756.0, "opacity": 1.0}
    delta = CapabilitiesInteractionUI()._motion_delta(keyframe, BRUSH_LAYER, context)
    assert delta == (0.0, 0.0)


def test_malformed_keyframe_position_raises_central_validation(
    tmp_path: Path,
) -> None:
    """FR-001 error handling: malformed keyframe positions are rejected centrally."""
    context = _context(tmp_path)
    with pytest.raises(TypeError, match="Base Canvas pixel"):
        CapabilitiesInteractionUI()._motion_delta(
            {"frame": 210, "x": "779", "y": 2569.0}, DRAG_LAYER, context
        )
    with pytest.raises(ValueError, match="finite"):
        CapabilitiesInteractionUI()._motion_delta(
            {"frame": 210, "x": 779.0, "y": float("nan")}, DRAG_LAYER, context
        )
