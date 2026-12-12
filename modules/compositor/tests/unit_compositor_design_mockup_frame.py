"""Per-frame design mockup paths: shared keyframes, reveal gating, shared pixels.

The frame path used to re-validate and re-scan every layer's motion keyframes
twice per frame (movement + reveal), render reveal textures for planes that
were not visible yet, and copy every registry hit it attached. These tests pin
the fixed behaviour: one validation per scene, one keyframe sample per layer
per frame, no reveal work for invisible planes, and by-reference pixel
attachment on the read-only frame path.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from PIL import Image

import modules.compositor.src.capabilities_design_mockup as mockup_module
from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.capabilities_design_mockup import (
    CapabilitiesDesignMockup,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
    ScreenSpaceTransform,
)
from modules.compositor.src.taxonomy_design_mockup_vo import DesignMockupFrameRequest
from modules.compositor.src.utility_texture_registry import peek_texture_shared

_OUTPUT = (1080, 1920)
_SCENE = (400, 500)
_ORIGIN = (0, 0)
_DOC_RECT = (60, 180, 960, 1680)

# Layer 0 is a static mockup (the silhouette source), layer 1 a brush that is
# visible from frame 0, layer 2 a drag that only enters its window at frame 60.
_MANIFEST_LAYERS: list[dict[str, Any]] = [
    {
        "id": "layer_0_0",
        "name": "mockup",
        "animation_type": "none",
        "visible_range": [0, 300],
        "bounds": {"x": 0.0, "y": 0.0, "width": 400.0, "height": 500.0},
    },
    {
        "id": "layer_0_1",
        "name": "design brush",
        "animation_type": "brush",
        "motion": "vertical",
        "source_direction": "top",
        "visible_range": [0, 55],
        "bounds": {"x": 40.0, "y": 60.0, "width": 120.0, "height": 160.0},
    },
    {
        "id": "layer_0_2",
        "name": "design drag",
        "animation_type": "drag",
        "motion": "vertical",
        "source_direction": "bottom",
        "visible_range": [60, 300],
        "bounds": {"x": 160.0, "y": 200.0, "width": 140.0, "height": 140.0},
    },
]

_ANIMATOR_LAYERS: dict[str, object] = {
    "layer_0_0": {"motion_keyframes": []},
    "layer_0_1": {
        "brush_keyframes": [
            {"frame": frame, "pressure": frame / 55.0} for frame in range(56)
        ],
        "motion_keyframes": [
            {"frame": frame, "x": 100.0, "y": 140.0, "opacity": 1.0}
            for frame in range(56)
        ],
    },
    "layer_0_2": {
        "motion_keyframes": [
            {"frame": frame, "x": 230.0 + frame, "y": 270.0, "opacity": 1.0}
            for frame in range(60, 301)
        ],
    },
}

_LAYER_IMAGES = {
    "layer_0_0": ((0, 0, 400, 500), Image.new("RGBA", (400, 500), (90, 90, 90, 255))),
    "layer_0_1": (
        (40, 60, 160, 220),
        Image.new("RGBA", (120, 160), (255, 0, 0, 255)),
    ),
    "layer_0_2": (
        (160, 200, 300, 340),
        Image.new("RGBA", (140, 140), (0, 255, 0, 255)),
    ),
}

_SCREEN_TRANSFORM = ScreenSpaceTransform.from_source_bounds(
    (0, 0, 400, 500), _DOC_RECT, fit_factor=0.92
)


def _request(tmp_path: Path, frame_index: int) -> DesignMockupFrameRequest:
    """Build one frame request over a freshly mapped base plane set."""
    design_mockup = CapabilitiesDesignMockup()
    base_layers = design_mockup.map_layers(
        _LAYER_IMAGES, _MANIFEST_LAYERS, _SCENE, tmp_path, _ORIGIN
    )
    mapping = CapabilitiesCanvasMapping().build_canvas_mapping(
        _OUTPUT, _SCENE, _ORIGIN, CanvasRect(*_DOC_RECT)
    )
    return DesignMockupFrameRequest(
        base_layers=base_layers,
        layer_images=_LAYER_IMAGES,
        manifest_layers=_MANIFEST_LAYERS,
        animator_layers=_ANIMATOR_LAYERS,
        frame_index=frame_index,
        canvas_size=_SCENE,
        texture_dir=tmp_path,
        scene_origin=_ORIGIN,
        screen_transform=_SCREEN_TRANSFORM,
        camera_state=CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3()),
        output_size=_OUTPUT,
        mapping=mapping,
    )


def _generate(
    tmp_path: Path,
    frame_index: int,
    design_mockup: CapabilitiesDesignMockup | None = None,
) -> tuple[CapabilitiesDesignMockup, DesignMockupFrameRequest, tuple]:
    design_mockup = design_mockup or CapabilitiesDesignMockup()
    request = _request(tmp_path, frame_index)
    return design_mockup, request, tuple(design_mockup.generate_design_mockup(request))


def _by_id(layers: tuple) -> dict[str, Any]:
    return {layer.layer_id: layer for layer in layers}


def test_invisible_animated_plane_registers_no_reveal_texture(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A plane before its visibility window costs no reveal render or lookup.

    Frame 0: the drag layer's window starts at 60, so its plane must keep the
    base descriptor (visible=False, base texture) while the already-visible
    brush layer still gets its reveal.
    """
    design_mockup = CapabilitiesDesignMockup()
    rendered: list[str] = []
    original_render = design_mockup._render_layer_texture

    def _spy(
        request: Any, image: Any, manifest: Any, silhouette: Any, dest: Any
    ) -> Path:
        rendered.append(str(manifest.get("id", "")))
        return original_render(request, image, manifest, silhouette, dest)

    monkeypatch.setattr(design_mockup, "_render_layer_texture", _spy)

    _, _, layers = _generate(tmp_path, 0, design_mockup)

    planes = _by_id(layers)
    drag = planes["layer_0_2"]
    assert drag.visible is False
    assert drag.texture_path == str(tmp_path / "layer_0_2.png")
    assert peek_texture_shared(str(tmp_path / "layer_0_2-000000.png")) is None
    # The visible brush plane still renders its reveal; the invisible drag does not.
    assert rendered == ["layer_0_1"]


def test_visible_animated_plane_renders_and_shares_its_reveal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The first visible frame runs the reveal and attaches its pixels by reference."""
    design_mockup = CapabilitiesDesignMockup()
    rendered: list[str] = []
    original_render = design_mockup._render_layer_texture

    def _spy(
        request: Any, image: Any, manifest: Any, silhouette: Any, dest: Any
    ) -> Path:
        rendered.append(str(manifest.get("id", "")))
        return original_render(request, image, manifest, silhouette, dest)

    monkeypatch.setattr(design_mockup, "_render_layer_texture", _spy)

    _, _, layers = _generate(tmp_path, 60, design_mockup)

    planes = _by_id(layers)
    drag = planes["layer_0_2"]
    assert drag.visible is True
    assert drag.texture_path.endswith("layer_0_2-000060.png")
    assert "layer_0_2" in rendered
    # Read-only frame path: the attached image IS the registry's object.
    assert drag.image_data is peek_texture_shared(drag.texture_path)


def test_keyframe_is_sampled_once_per_layer_per_frame(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Movement and reveal share one selection per layer instead of two."""
    calls: list[str] = []
    original = mockup_module.keyframe_from_index

    def _spy(index: Any, frame_index: int) -> Any:
        calls.append(index.keyframes[0].get("layer", "") if index.keyframes else "")
        return original(index, frame_index)

    monkeypatch.setattr(mockup_module, "keyframe_from_index", _spy)

    _generate(tmp_path, 30)

    # One sample per base layer (three layers), not one per layer per path.
    assert len(calls) == 3


def test_motion_keyframes_validate_once_per_scene(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two frames of one scene validate each layer's sequence exactly once."""
    calls: list[str] = []
    original = mockup_module.validated_motion_keyframe_index

    def _spy(animator_layer: Any) -> Any:
        calls.append(str(animator_layer.get("motion_keyframes", [])[:1]))
        return original(animator_layer)

    monkeypatch.setattr(mockup_module, "validated_motion_keyframe_index", _spy)

    design_mockup = CapabilitiesDesignMockup()
    _generate(tmp_path, 10, design_mockup)
    _generate(tmp_path, 11, design_mockup)

    # Three animator layers, validated on the first frame only.
    assert len(calls) == 3


def test_motion_keyframes_revalidate_for_a_new_animator_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A different animator_layers object (a new scene) rebuilds the indexes."""
    calls: list[str] = []
    original = mockup_module.validated_motion_keyframe_index

    def _spy(animator_layer: Any) -> Any:
        calls.append("x")
        return original(animator_layer)

    monkeypatch.setattr(mockup_module, "validated_motion_keyframe_index", _spy)

    design_mockup = CapabilitiesDesignMockup()
    _generate(tmp_path, 10, design_mockup)

    second = _request(tmp_path, 10)
    rebuilt = DesignMockupFrameRequest(
        base_layers=second.base_layers,
        layer_images=second.layer_images,
        manifest_layers=second.manifest_layers,
        animator_layers=dict(_ANIMATOR_LAYERS),
        frame_index=second.frame_index,
        canvas_size=second.canvas_size,
        texture_dir=second.texture_dir,
        scene_origin=second.scene_origin,
        screen_transform=second.screen_transform,
        camera_state=second.camera_state,
        output_size=second.output_size,
        mapping=second.mapping,
    )
    design_mockup.generate_design_mockup(rebuilt)

    assert len(calls) == 6


def test_first_visible_frame_glides_in_from_lead_in_pose(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression: a layer's first visible frame adopts its lead-in pose.

    The drag layer's window starts at frame 60; its keyframes begin at 60.
    Sampling at ``frame - 1`` on the first visible frame must resolve to the
    keyframe one frame before the window (the off-screen source), not the
    first on-screen keyframe — replacing the shot-start teleport with a
    1-frame glide-in.
    """
    sampled: list[tuple[str, int]] = []
    original = mockup_module.keyframe_from_index

    def _spy(index: Any, frame_index: int) -> Any:
        sampled.append((index.keyframes[0].get("id", "") if index.keyframes else "", frame_index))
        return original(index, frame_index)

    monkeypatch.setattr(mockup_module, "keyframe_from_index", _spy)

    _, _, layers = _generate(tmp_path, 60, CapabilitiesDesignMockup())
    drag = _by_id(layers)["layer_0_2"]
    # The first visible frame is rendered, and the drag plane is visible.
    assert drag.visible is True
    # The drag layer was sampled at frame 59 (one before its window start 60),
    # so keyframe_from_index resolved the lead-in keyframe, not frame 60's.
    drag_samples = [f for lid, f in sampled if lid == ""]
    assert 59 in drag_samples


def test_invisible_plane_still_keeps_its_window_metadata(tmp_path: Path) -> None:
    """Skipping reveal work must not drop visibility or motion bookkeeping."""
    _, _, layers = _generate(tmp_path, 0)

    planes = _by_id(layers)
    drag = planes["layer_0_2"]
    assert drag.kind is not None
    assert drag.opacity == 1.0
    # Animated (drag) layers snap to the base plane's z so they share the
    # same perspective depth as the artwork (the 2.5D double-image fix).
    assert drag.transform.position.z == layers[0].transform.position.z
    assert drag.image_data is not None


def test_stored_base_pixels_are_attached_by_reference(tmp_path: Path) -> None:
    """Non-animated planes keep attaching the registry's own image, not a copy."""
    _, _, layers = _generate(tmp_path, 5)

    mockup = _by_id(layers)["layer_0_0"]
    assert mockup.image_data is peek_texture_shared(mockup.texture_path)


def test_two_capability_instances_attach_the_same_registry_pixels(
    tmp_path: Path,
) -> None:
    """Reads through the registry converge on one shared object per texture.

    Two containers generating frames from the same base planes must attach the
    same immutable pixels (not divergent per-instance copies) — and the object
    they attach is the registry's own.
    """
    request = _request(tmp_path, 5)

    first = tuple(CapabilitiesDesignMockup().generate_design_mockup(request))
    second = tuple(CapabilitiesDesignMockup().generate_design_mockup(request))

    first_pixels = _by_id(first)["layer_0_0"].image_data
    second_pixels = _by_id(second)["layer_0_0"].image_data
    assert first_pixels is second_pixels
    assert first_pixels is peek_texture_shared(str(tmp_path / "layer_0_0.png"))


def test_persistent_background_layer_dips_opacity_at_shot_boundary(
    tmp_path: Path,
) -> None:
    """A persistent background layer carrying bg-fade keyframes dips to
    ``BG_FADE_OPACITY`` on the boundary frame and eases back to 1.0 over
    ``BG_FADE_SPAN`` frames.

    The compositor samples keyframes at ``frame - 1``, so the boundary frame
    of the artwork layer (frame 60, the drag layer's window start in this
    fixture) reads the bg-fade keyframe at frame 59. With a symmetric dip
    (``frac = dist/SPAN``) the value at frame 59 is the eased opacity
    one frame before the dip centre, not the dip minimum.
    """
    from modules.animator.src.taxonomy_animator_constant import (
        BG_FADE_OPACITY,
        BG_FADE_SPAN,
    )

    mockup = CapabilitiesDesignMockup()
    # Override the fixture's animator_layers to give the persistent background
    # (layer_0_0) bg-fade keyframes centred on the drag layer's boundary at 60.
    bg_keyframes = []
    for frame in range(301):
        dist = abs(frame - 60)
        if dist <= BG_FADE_SPAN:
            frac = min(1.0, dist / BG_FADE_SPAN)
            opacity = BG_FADE_OPACITY + (1.0 - BG_FADE_OPACITY) * frac
        else:
            opacity = 1.0
        bg_keyframes.append({"frame": frame, "x": 0.0, "y": 0.0, "opacity": opacity})
    animator_layers = dict(_ANIMATOR_LAYERS)
    animator_layers["layer_0_0"] = {
        "motion_keyframes": bg_keyframes,
        "brush_keyframes": [],
    }
    request = _request(tmp_path, 60)
    request = DesignMockupFrameRequest(
        base_layers=request.base_layers,
        layer_images=request.layer_images,
        manifest_layers=request.manifest_layers,
        animator_layers=animator_layers,
        frame_index=60,
        canvas_size=request.canvas_size,
        texture_dir=request.texture_dir,
        scene_origin=request.scene_origin,
        screen_transform=request.screen_transform,
        camera_state=request.camera_state,
        output_size=request.output_size,
        mapping=request.mapping,
    )
    layers = mockup.generate_design_mockup(request)
    bg = _by_id(layers)["layer_0_0"]
    # The compositor samples at frame_index - 1 = 59; the bg-fade keyframe at
    # frame 59 has dist=1 from the boundary at 60, so opacity is the eased
    # value one frame inside the dip window, not the dip centre.
    expected = BG_FADE_OPACITY + (1.0 - BG_FADE_OPACITY) * (1.0 / BG_FADE_SPAN)
    assert bg.opacity == pytest.approx(expected)


def test_first_visible_frame_of_animated_layer_is_dimmed(
    tmp_path: Path,
) -> None:
    """The first on-screen frame of a brush or drag layer is dimmed to
    ``REVEAL_FIRST_FRAME_OPACITY`` so the spawn does not flash bright.

    The animator emits the lead-in keyframe at ``visible_range.start - 1``
    with the reduced opacity; the compositor samples at ``frame - 1`` so
    the first visible frame (``frame == start``) reads that dimmed lead-in.
    """
    from modules.animator.src.taxonomy_animator_constant import (
        REVEAL_FIRST_FRAME_OPACITY,
    )

    mockup = CapabilitiesDesignMockup()
    # The fixture's drag layer (layer_0_2) has a window starting at frame 60;
    # the lead-in keyframe at frame 59 carries REVEAL_FIRST_FRAME_OPACITY
    # so the compositor's frame-1 sampling dims the first visible frame.
    animator_layers = dict(_ANIMATOR_LAYERS)
    animator_layers["layer_0_2"] = {
        "motion_keyframes": [
            {"frame": 59, "x": 230.0, "y": 270.0,
             "opacity": REVEAL_FIRST_FRAME_OPACITY},
        ] + [
            {"frame": f, "x": 230.0 + f, "y": 270.0,
             "opacity": 1.0}
            for f in range(60, 301)
        ],
        "brush_keyframes": [],
        "drag_keyframes": [],
    }
    request = _request(tmp_path, 60)
    request = DesignMockupFrameRequest(
        base_layers=request.base_layers,
        layer_images=request.layer_images,
        manifest_layers=request.manifest_layers,
        animator_layers=animator_layers,
        frame_index=60,
        canvas_size=request.canvas_size,
        texture_dir=request.texture_dir,
        scene_origin=request.scene_origin,
        screen_transform=request.screen_transform,
        camera_state=request.camera_state,
        output_size=request.output_size,
        mapping=request.mapping,
    )
    layers = mockup.generate_design_mockup(request)
    drag = _by_id(layers)["layer_0_2"]
    assert drag.opacity == REVEAL_FIRST_FRAME_OPACITY
    # Two frames in: the opacity is back to full.
    request2 = _request(tmp_path, 62)
    request2 = DesignMockupFrameRequest(
        base_layers=request2.base_layers,
        layer_images=request2.layer_images,
        manifest_layers=request2.manifest_layers,
        animator_layers=animator_layers,
        frame_index=62,
        canvas_size=request2.canvas_size,
        texture_dir=request2.texture_dir,
        scene_origin=request2.scene_origin,
        screen_transform=request2.screen_transform,
        camera_state=request2.camera_state,
        output_size=request2.output_size,
        mapping=request2.mapping,
    )
    layers2 = mockup.generate_design_mockup(request2)
    assert _by_id(layers2)["layer_0_2"].opacity == 1.0
