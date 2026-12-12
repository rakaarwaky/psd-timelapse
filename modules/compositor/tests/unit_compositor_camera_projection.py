import math

import pytest

from modules.animator.src.utility_animator_silk_easing import silk_ease
from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraKeyframe,
    CameraMotion,
)
from modules.compositor.src.utility_camera_framing import (
    camera_target_for_layer,
    compute_frame_camera_state,
)


def test_outro_camera_has_fallback_offset_then_settles() -> None:
    """Final framing must retain subtle motion before reaching the exact overview."""
    layer = {
        "id": "hero",
        "name": "hero",
        "animation_type": "drag",
        "visible_range": [30, 120],
    }
    images = {"hero": ((400, 300, 600, 500), None)}

    mid = camera_target_for_layer(
        layer,
        images,
        {},
        125,
        (1000, 800),
        ease=silk_ease,
        final_end_frame=120,
    )
    settled = camera_target_for_layer(
        layer,
        images,
        {},
        170,
        (1000, 800),
        ease=silk_ease,
        final_end_frame=120,
    )

    assert mid != settled
    assert settled == pytest.approx((500.0, 400.0, 1.0))


def test_camera_motion_interpolates_pan_tilt_and_zoom() -> None:
    motion = CameraMotion(
        (
            CameraKeyframe(
                frame_index=0,
                pan_x=0.0,
                pan_y=0.0,
                tilt_x_degrees=0.0,
                tilt_y_degrees=0.0,
                zoom=1.0,
            ),
            CameraKeyframe(
                frame_index=10,
                pan_x=100.0,
                pan_y=-40.0,
                tilt_x_degrees=20.0,
                tilt_y_degrees=30.0,
                zoom=2.0,
            ),
        )
    )

    sampled = motion.sample(5)

    assert sampled.frame_index == 5
    assert sampled.pan_x == pytest.approx(50.0)
    assert sampled.pan_y == pytest.approx(-20.0)
    assert sampled.tilt_x_degrees == pytest.approx(10.0)
    assert sampled.tilt_y_degrees == pytest.approx(15.0)
    assert sampled.zoom == pytest.approx(1.5)


def test_camera_motion_clamps_outside_keyframe_range() -> None:
    first = CameraKeyframe(frame_index=10, pan_x=-20.0, zoom=1.25)
    last = CameraKeyframe(frame_index=20, pan_x=80.0, zoom=2.0)
    motion = CameraMotion((first, last))

    assert motion.sample(0) == first
    assert motion.sample(30) == last


def test_camera_state_from_motion_applies_pan_tilt_and_zoom() -> None:
    capability = CapabilitiesCameraProjection(
        default_distance=1000.0, default_focal_length=50.0
    )
    motion = CameraMotion(
        (
            CameraKeyframe(
                frame_index=0,
                pan_x=100.0,
                pan_y=-50.0,
                tilt_x_degrees=30.0,
                tilt_y_degrees=45.0,
                zoom=2.0,
            ),
        )
    )

    state = capability.camera_state_from_motion(0, motion, (1080, 1920))

    distance = 500.0
    pitch = math.radians(30.0)
    yaw = math.radians(45.0)
    horizontal_distance = distance * math.cos(pitch)
    assert state.target.x == pytest.approx(100.0)
    assert state.target.y == pytest.approx(-50.0)
    assert state.position.x == pytest.approx(
        100.0 + horizontal_distance * math.sin(yaw)
    )
    assert state.position.y == pytest.approx(-50.0 + distance * math.sin(pitch))
    assert state.position.z == pytest.approx(horizontal_distance * math.cos(yaw))
    assert state.focal_length == pytest.approx(50.0)


def test_world_anchor_maps_output_center_to_requested_plane() -> None:
    capability = CapabilitiesCameraProjection(
        default_distance=1000.0, default_focal_length=50.0
    )
    camera = CameraState(
        position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0
    )

    anchor = capability.world_anchor_for_output_point(
        (1080, 1920), (540.0, 960.0), camera, plane_z=0.0
    )

    assert anchor.x == pytest.approx(0.0)
    assert anchor.y == pytest.approx(0.0)
    assert anchor.z == pytest.approx(0.0)


def test_transform_helpers_carry_inline_image_data() -> None:
    """Scale/anchor must keep the layer's inline pixels; the registry is the
    only other carrier, and the renderer falls back to a texture_path that was
    never written to disk when both are lost (layer_*.png decode failures)."""
    from PIL import Image

    from modules.compositor.src.taxonomy_compositor_scene_vo import (
        SceneLayer,
        SceneLayerKind,
    )
    from modules.compositor.src.utility_camera_framing import (
        anchor_scene_layers,
        scale_scene_layers,
    )

    pixels = Image.new("RGBA", (4, 4), (1, 2, 3, 255))
    layer = SceneLayer(
        layer_id="layer_1",
        name="layer one",
        kind=SceneLayerKind.MOCKUP,
        texture_path="/does/not/exist/scene-textures/layer_1.png",
        image_data=pixels,
    )
    anchored = anchor_scene_layers(scale_scene_layers((layer,), 0.5), {0.0: Vector3()})

    assert len(anchored) == 1
    assert anchored[0].image_data is pixels
    assert anchored[0].texture_path == layer.texture_path


def test_scene_scale_matches_safe_zone_at_reference_plane_depth() -> None:
    from modules.compositor.src.taxonomy_compositor_vo import (
        CanvasMapping,
        CanvasRect,
    )

    mapping = CanvasMapping.from_scene_bounds(
        (1080, 1920), (1254, 1298), (0, 0), CanvasRect(107, 258, 973, 1358)
    )
    camera = CameraState(
        position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0
    )

    scale = mapping.safe_zone_world_scale(0.5531738437001595, camera)

    assert scale == pytest.approx(0.20100954545454552)


def test_output_plane_scale_covers_perspective_viewport() -> None:
    capability = CapabilitiesCameraProjection(
        default_distance=1000.0, default_focal_length=50.0
    )
    camera = CameraState(
        position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0
    )

    scale = capability.plane_scale_for_full_frame((1080, 1920), camera, plane_z=31.0)

    field_of_view = 2.0 * math.atan(36.0 / (2.0 * 50.0))
    visible_height = 2.0 * (1000.0 - 31.0) * math.tan(field_of_view / 2.0)
    assert scale * 1920.0 == pytest.approx(visible_height * 1.02)


def test_output_plane_scale_accounts_for_camera_pan() -> None:
    capability = CapabilitiesCameraProjection(
        default_distance=1000.0, default_focal_length=50.0
    )
    camera = CameraState(
        position=Vector3(80.0, -120.0, 1000.0),
        target=Vector3(80.0, -120.0, 0.0),
        focal_length=50.0,
    )

    centered = capability.plane_scale_for_full_frame(
        (1080, 1920), camera, plane_z=31.0, plane_center=camera.target
    )
    panned = capability.plane_scale_for_full_frame(
        (1080, 1920), camera, plane_z=31.0, plane_center=Vector3()
    )

    assert panned > centered


def test_camera_motion_rejects_invalid_keyframes() -> None:
    with pytest.raises(ValueError, match="zoom must be positive"):
        CameraKeyframe(frame_index=0, zoom=0.0)
    with pytest.raises(ValueError, match="sorted"):
        CameraMotion((CameraKeyframe(frame_index=10), CameraKeyframe(frame_index=0)))
    with pytest.raises(ValueError, match="unique"):
        CameraMotion((CameraKeyframe(frame_index=0), CameraKeyframe(frame_index=0)))


def test_compute_frame_camera_state_amplifies_layer_pan_onto_screen() -> None:
    """FR-005 camera feel: layer-to-layer focus shifts must translate to a
    clearly visible on-screen pan (>= ~15% of the 1080px output width)."""
    from modules.compositor.src.taxonomy_compositor_constant import (
        CAMERA_PAN_BOUND,
    )

    scene_size = (1500, 1500)
    scene_origin = (0, 0)
    scene_scale = 0.6324082934609251  # matches sycan-front-shirt fixture fit
    camera_distance = 1800.0

    # Two animated layers whose focus points sit on opposite sides of the scene.
    left = {
        "id": "L",
        "name": "design left",
        "animation_type": "drag",
        "visible_range": [0, 99],
    }
    right = {
        "id": "R",
        "name": "design right",
        "animation_type": "drag",
        "visible_range": [180, 284],
    }
    # bounds centered far to the left / right of the scene center (750, 750).
    layer_images = {
        "L": ((0, 300, 200, 500), None),
        "R": ((1300, 300, 1500, 500), None),
    }
    # Frame 0 -> left active; frame 200 -> right active (no blend weight).
    manifest = [left, right]
    animator = {
        "L": {"motion_keyframes": [{"frame": 0, "x": 100, "y": 400}]},
        "R": {"motion_keyframes": [{"frame": 180, "x": 1400, "y": 400}]},
    }

    state_left = compute_frame_camera_state(
        manifest,
        layer_images,
        animator,
        0,
        scene_size,
        scene_origin,
        scene_scale,
        camera_distance,
        ease=silk_ease,
    )
    state_right = compute_frame_camera_state(
        manifest,
        layer_images,
        animator,
        200,
        scene_size,
        scene_origin,
        scene_scale,
        camera_distance,
        ease=silk_ease,
    )

    # Screen-space pan = target offset (world) * px-per-world-unit at the plane.
    # With focal 52mm, output height 1920, depth = 1800 - plane_z, the pan bound
    # (CAMERA_PAN_BOUND) must project to >= ~160px on the 1080px-wide output.
    px_per_world_unit = 2.1765461456559327  # measured at z=1, focal 52, height 1920
    screen_pan_px = abs(state_right.target.x - state_left.target.x) * px_per_world_unit

    assert state_left.target.x < -10.0
    assert state_right.target.x > 10.0
    assert screen_pan_px >= 160.0
    assert abs(state_left.target.x) <= CAMERA_PAN_BOUND
    assert abs(state_right.target.x) <= CAMERA_PAN_BOUND


def test_outro_recenter_shares_pullback_clock_diagonal() -> None:
    """Outro must retreat diagonally: lateral recenter runs WHILE the zoom
    pulls back, not as a straight dolly that only slides to center once the
    zoom has nearly settled (the detik 16->17 straight-back-then-slide bug)."""
    from modules.compositor.src.taxonomy_compositor_constant import (
        OUTRO_CAMERA_LEAD_FRAMES,
        OUTRO_CAMERA_SETTLE_FRAMES,
    )

    scene_size = (1500, 1500)
    scene_origin = (0, 0)
    scene_scale = 0.6324082934609251
    camera_distance = 1800.0
    final_end = 120
    outro_start = final_end - OUTRO_CAMERA_LEAD_FRAMES

    layer = {
        "id": "hero",
        "name": "hero",
        "animation_type": "drag",
        "visible_range": [30, final_end],
    }
    images = {"hero": ((400, 300, 600, 500), None)}
    manifest = [layer]

    def pos_x(frame: int) -> float:
        return compute_frame_camera_state(
            manifest,
            images,
            {},
            frame,
            scene_size,
            scene_origin,
            scene_scale,
            camera_distance,
            ease=silk_ease,
        ).position.x

    start_x = abs(pos_x(outro_start))
    # A third of the way through the settle the lateral move must already be
    # well underway. On the old zoom-gated pan this frame still read ~1.0x the
    # start offset (the zoom had not yet dropped near 1.0); a diagonal pull-back
    # has ~1/3 of it gone by now.
    third_x = abs(pos_x(outro_start + OUTRO_CAMERA_SETTLE_FRAMES // 3))
    assert third_x < start_x * 0.95
    assert third_x >= start_x * 0.2
    # And it must fully settle to the exact center by the end of the settle.
    assert abs(pos_x(outro_start + OUTRO_CAMERA_SETTLE_FRAMES + 2)) == pytest.approx(
        0.0, abs=1e-6
    )


def test_compute_frame_camera_state_zooms_in_for_small_action_layers() -> None:
    """Action close-up: a small brush/drag target must pull the camera
    meaningfully closer (distance drops well below the nominal distance)."""
    scene_size = (1500, 1500)
    scene_origin = (0, 0)
    scene_scale = 0.6324082934609251
    camera_distance = 1800.0

    layer = {
        "id": "S",
        "name": "brush small",
        "animation_type": "brush",
        "visible_range": [0, 284],
    }
    # A tiny layer (40x40) -> small relative size -> large zoom -> close-up.
    layer_images = {"S": ((730, 730, 770, 770), None)}
    animator = {"S": {"motion_keyframes": [{"frame": 0, "x": 750, "y": 750}]}}

    state = compute_frame_camera_state(
        [layer],
        layer_images,
        animator,
        0,
        scene_size,
        scene_origin,
        scene_scale,
        camera_distance,
        ease=silk_ease,
    )

    # Close-up: camera distance must drop by at least 30% vs nominal.
    assert state.position.z < camera_distance * 0.7
    assert state.position.z < 1400.0


def test_camera_focus_dive_follows_drag_entrance_direction() -> None:
    """The camera's lead-in focus must sit on the drag layer's SOURCE edge,
    not a fixed downward bias, so the camera leads the layer on-screen
    instead of moving against it (the top->bottom drag bug)."""
    scene_size = (1500, 1500)
    # A tall layer so the source-edge offset (layer_h * 0.5) is clearly
    # distinguishable from the layer center on either side.
    images = {"hero": ((400, 400, 600, 800), None)}

    def focus_y(source_direction: str, frame_index: int = 31) -> float:
        layer = {
            "id": "hero",
            "name": "hero",
            "animation_type": "drag",
            "source_direction": source_direction,
            "visible_range": [30, 120],
        }
        _, fy, _ = camera_target_for_layer(
            layer,
            images,
            {},
            frame_index,
            scene_size,
            ease=silk_ease,
        )
        return fy

    center_y = (400.0 + 800.0) / 2.0  # 600
    early_top = focus_y("top")
    early_bottom = focus_y("bottom")
    # Early in the shot (frame 31 of [30, 120]) the camera still leads on the
    # source edge: a "top" entrance frames ABOVE the layer center, a "bottom"
    # entrance frames BELOW it — the two are opposite sides of the center.
    assert early_top < center_y
    assert early_bottom > center_y
    assert early_top != early_bottom
    # By the range end the focus has settled exactly on the layer center for
    # every entrance direction.
    assert focus_y("top", 120) == pytest.approx(center_y)
    assert focus_y("bottom", 120) == pytest.approx(center_y)
    assert focus_y("center", 120) == pytest.approx(center_y)


def test_capability_injects_canonical_silk_ease_into_framing() -> None:
    """AES201 wiring lock: the framing utility no longer owns a curve copy, so
    the capability must inject the shared silk curve. A drag layer's mid-window
    focus must equal the direct utility call using the canonical ``silk_ease``.
    """
    scene_size = (1500, 1500)
    scene_origin = (0, 0)
    scene_scale = 0.6324082934609251
    camera_distance = 1800.0
    layer = {
        "id": "D",
        "name": "drag mid",
        "animation_type": "drag",
        "visible_range": [0, 100],
    }
    layer_images = {"drag mid": ((600, 600, 900, 900), None)}
    manifest = [layer]
    animator: dict[str, object] = {}

    capability = CapabilitiesCameraProjection()
    for frame_index in (10, 40, 60, 90):
        via_capability = capability.compute_frame_camera_state(
            manifest,
            layer_images,
            animator,
            frame_index,
            scene_size,
            scene_origin,
            scene_scale,
            camera_distance,
        )
        via_utility = compute_frame_camera_state(
            manifest,
            layer_images,
            animator,
            frame_index,
            scene_size,
            scene_origin,
            scene_scale,
            camera_distance,
            ease=silk_ease,
        )
        assert via_capability.position == via_utility.position
        assert via_capability.target == via_utility.target
