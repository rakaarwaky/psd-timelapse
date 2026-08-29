import math

import pytest

from modules.compositor.src.capabilities_camera_projection import (
    CapabilitiesCameraProjection,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraKeyframe,
    CameraMotion,
    CameraState,
    Vector3,
)


def test_camera_motion_interpolates_pan_tilt_and_zoom() -> None:
    motion = CameraMotion(
        (
            CameraKeyframe(frame_index=0, pan_x=0.0, pan_y=0.0, tilt_x_degrees=0.0, tilt_y_degrees=0.0, zoom=1.0),
            CameraKeyframe(frame_index=10, pan_x=100.0, pan_y=-40.0, tilt_x_degrees=20.0, tilt_y_degrees=30.0, zoom=2.0),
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
    capability = CapabilitiesCameraProjection(default_distance=1000.0, default_focal_length=50.0)
    motion = CameraMotion(
        (CameraKeyframe(frame_index=0, pan_x=100.0, pan_y=-50.0, tilt_x_degrees=30.0, tilt_y_degrees=45.0, zoom=2.0),)
    )

    state = capability.camera_state_from_motion(0, motion, (1080, 1920))

    distance = 500.0
    pitch = math.radians(30.0)
    yaw = math.radians(45.0)
    horizontal_distance = distance * math.cos(pitch)
    assert state.target.x == pytest.approx(100.0)
    assert state.target.y == pytest.approx(-50.0)
    assert state.position.x == pytest.approx(100.0 + horizontal_distance * math.sin(yaw))
    assert state.position.y == pytest.approx(-50.0 + distance * math.sin(pitch))
    assert state.position.z == pytest.approx(horizontal_distance * math.cos(yaw))
    assert state.focal_length == pytest.approx(50.0)


def test_world_anchor_maps_output_center_to_requested_plane() -> None:
    capability = CapabilitiesCameraProjection(default_distance=1000.0, default_focal_length=50.0)
    camera = CameraState(position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0)

    anchor = capability.world_anchor_for_output_point((1080, 1920), (540.0, 960.0), camera, plane_z=0.0)

    assert anchor.x == pytest.approx(0.0)
    assert anchor.y == pytest.approx(0.0)
    assert anchor.z == pytest.approx(0.0)


def test_scene_scale_matches_safe_zone_at_reference_plane_depth() -> None:
    from modules.shared.src.compositor.taxonomy_compositor_vo import (
        CanvasMapping,
        CanvasRect,
    )
    mapping = CanvasMapping.from_scene_bounds((1080, 1920), (1254, 1298), (0, 0), CanvasRect(107, 258, 973, 1358))
    camera = CameraState(position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0)

    scale = mapping.safe_zone_world_scale(0.5531738437001595, camera)

    assert scale == pytest.approx(0.20100954545454552)


def test_output_plane_scale_covers_perspective_viewport() -> None:
    capability = CapabilitiesCameraProjection(default_distance=1000.0, default_focal_length=50.0)
    camera = CameraState(position=Vector3(0.0, 0.0, 1000.0), target=Vector3(), focal_length=50.0)

    scale = capability.plane_scale_for_full_frame((1080, 1920), camera, plane_z=31.0)

    field_of_view = 2.0 * math.atan(36.0 / (2.0 * 50.0))
    visible_height = 2.0 * (1000.0 - 31.0) * math.tan(field_of_view / 2.0)
    assert scale * 1920.0 == pytest.approx(visible_height * 1.02)


def test_output_plane_scale_accounts_for_camera_pan() -> None:
    capability = CapabilitiesCameraProjection(default_distance=1000.0, default_focal_length=50.0)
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
