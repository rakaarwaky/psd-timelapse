"""Regression: Photoshop UI chrome must stay screen-fixed under camera zoom.

The z=31 overlay plane uses ``mapping.output_plane_world_scale(camera, plane_z)``,
which already counteracts perspective so an output-sized texture covers the
viewport at ANY camera distance. Multiplying that scale by the camera zoom
ratio (``UI_ZOOM_FACTOR = 1.0``, commit c5a5f44) cancels the compensation: the
chrome quad grows to ``camera_zoom x`` full-screen size and the header,
toolbars and Layers panel slide out of frame while the interaction overlay
(never zoomed) stays put — the "UI lokasi salah total" bug.

These tests project the composited ``photoshop-ui`` quad through the exact
rasterizer matrices and require it to cover the frame edges within +/-1 px for
zoom in {1.0, 1.5, 2.5} and pan in {-200, 0, +200} world units.
"""

from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pytest

from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorDependencies,
    CompositorOrchestrator,
)
from modules.compositor.src.capabilities_compositor_frame_composition import (
    CapabilitiesCompositorFrameComposition,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    CanvasMapping,
    CanvasRect,
    CompositedSceneVO,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    ScreenSpaceTransform,
    Vector3,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    layer_model_matrix,
    look_at,
    perspective,
)

OUTPUT_SIZE = (1080, 1920)
CAMERA_DISTANCE = 1800.0
UI_PLANE_Z = 31.0
EDGE_TOLERANCE_PX = 1.0

# zoom in {1.0, 1.5, 2.5} crossed with pan in {-200, 0, +200} world units.
CAMERA_PROFILES: tuple[tuple[float, float, float], ...] = tuple(
    (zoom, pan_x, pan_y)
    for zoom in (1.0, 1.5, 2.5)
    for pan_x, pan_y in ((0.0, 0.0), (200.0, 200.0), (-200.0, -200.0))
)


def _camera(zoom: float, pan_x: float, pan_y: float) -> CameraState:
    """Build the perspective camera a given zoom/pan pose resolves to."""
    return CameraState(
        position=Vector3(pan_x, pan_y, CAMERA_DISTANCE / max(zoom, 0.1)),
        target=Vector3(pan_x, pan_y, 0.0),
    )


def _scene(tmp_path: Path, total_frames: int) -> CompositedSceneVO:
    """Synthetic composited scene with a real CanvasMapping (no mocks in the math)."""
    output_size = OUTPUT_SIZE
    document_rect = CanvasRect(left=109.0, top=259.0, right=971.0, bottom=1358.0)
    mapping = CanvasMapping.from_scene_bounds(
        output_size=output_size,
        scene_size=(800, 600),
        scene_origin=(0, 0),
        document_rect=document_rect,
    )
    screen_transform = ScreenSpaceTransform.from_source_bounds(
        (0.0, 0.0, 800.0, 600.0),
        (109.0, 259.0, 971.0, 1358.0),
    )
    background = SceneLayer(
        layer_id="photoshop-workspace-background",
        name="Photoshop Workspace Background",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(tmp_path / "bg.png"),
    )
    canvas = SceneLayer(
        layer_id="document-canvas",
        name="Photoshop Document Canvas",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(tmp_path / "canvas.png"),
    )
    return CompositedSceneVO(
        source_path=tmp_path / "input.psd",
        scripting_manifest_path=tmp_path / "scripting.json",
        animator_manifest_path=tmp_path / "animator.json",
        total_frames=total_frames,
        fps=30.0,
        output_size=output_size,
        scene_tex_dir=tmp_path,
        manifest_layers=[],
        animator_layers={},
        layer_images={},
        canvas_size=(800, 600),
        scene_origin=(0, 0),
        design_mockup_layers=(),
        background_plane=background,
        canvas_plane=canvas,
        runtime_document_rect=(109, 259, 971, 1358),
        doc_canvas_rect=document_rect,
        screen_transform=screen_transform,
        mapping=mapping,
        camera_distance=CAMERA_DISTANCE,
        scene_fit_scale=mapping.scene_fit_scale,
        ui_scale=mapping.ui_scale,
        canvas_scale=mapping.output_plane_world_scale(plane_z=-100.0),
        interaction_scale=mapping.output_plane_world_scale(plane_z=100.0),
    )


def _orchestrator(cameras: list[CameraState]) -> CompositorOrchestrator:
    """Orchestrator whose per-frame camera states are driven explicitly."""
    design_mockup = MagicMock()
    design_mockup.generate_design_mockup.return_value = ()
    camera_projection = MagicMock()
    camera_projection.plane_scale_for_full_frame.return_value = 1.0
    camera_projection.compute_frame_camera_state.side_effect = cameras
    photoshop_ui = MagicMock()
    photoshop_ui.generate_photoshop_ui.return_value = None
    interaction_ui = MagicMock()
    interaction_ui.generate_interaction_ui.return_value = Path("cur.png")
    return CompositorOrchestrator(
        CompositorDependencies(
            scripting=MagicMock(),
            animator=MagicMock(),
            canvas_mapping=MagicMock(),
            interaction_ui=interaction_ui,
            photoshop_ui=photoshop_ui,
            design_mockup=design_mockup,
            camera_projection=camera_projection,
            config=PsdToMp4Config(width=OUTPUT_SIZE[0], height=OUTPUT_SIZE[1]),
            frame_composition=CapabilitiesCompositorFrameComposition(
                interaction_ui=interaction_ui,
                photoshop_ui=photoshop_ui,
                design_mockup=design_mockup,
                camera_projection=camera_projection,
            ),
        )
    )


def _projected_screen_corners(layer: SceneLayer, frame: SceneFrame):
    """Return the four projected corners of a layer quad in screen pixels."""
    view = look_at(frame.camera)
    projection = perspective(frame.camera, frame.output_size)
    mvp = projection @ view @ layer_model_matrix(layer, OUTPUT_SIZE[0], OUTPUT_SIZE[1])
    corners_local = [
        np.array([-0.5, 0.5, 0.0, 1.0]),
        np.array([-0.5, -0.5, 0.0, 1.0]),
        np.array([0.5, -0.5, 0.0, 1.0]),
        np.array([0.5, 0.5, 0.0, 1.0]),
    ]
    width, height = frame.output_size
    points = []
    for corner in corners_local:
        clip_p = mvp @ corner
        w_clip = clip_p[3] if abs(clip_p[3]) > 1e-6 else 1e-6
        ndc_x = clip_p[0] / w_clip
        ndc_y = clip_p[1] / w_clip
        points.append(((ndc_x + 1.0) * 0.5 * width, (1.0 - ndc_y) * 0.5 * height))
    return points


@pytest.mark.parametrize("zoom,pan_x,pan_y", CAMERA_PROFILES)
def test_ui_chrome_quad_is_screen_fixed_across_zoom_and_pan(
    tmp_path: Path, zoom: float, pan_x: float, pan_y: float
) -> None:
    """The projected chrome quad must hug the frame edges at every camera pose."""
    frame = next(
        _orchestrator([_camera(zoom, pan_x, pan_y)]).iter_frames(
            _scene(tmp_path, total_frames=1)
        )
    )
    ui_plane = next(layer for layer in frame.layers if layer.layer_id == "photoshop-ui")
    points = _projected_screen_corners(ui_plane, frame)
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    width, height = OUTPUT_SIZE

    assert min(xs) == pytest.approx(0.0, abs=EDGE_TOLERANCE_PX), (
        f"left chrome edge off-frame at zoom={zoom} pan=({pan_x},{pan_y}): {min(xs):.1f}"
    )
    assert max(xs) == pytest.approx(float(width), abs=EDGE_TOLERANCE_PX), (
        f"right chrome edge off-frame at zoom={zoom} pan=({pan_x},{pan_y}): {max(xs):.1f}"
    )
    assert min(ys) == pytest.approx(0.0, abs=EDGE_TOLERANCE_PX), (
        f"top chrome (header) edge off-frame at zoom={zoom} "
        f"pan=({pan_x},{pan_y}): {min(ys):.1f}"
    )
    assert max(ys) == pytest.approx(float(height), abs=EDGE_TOLERANCE_PX), (
        f"bottom chrome (panel) edge off-frame at zoom={zoom} "
        f"pan=({pan_x},{pan_y}): {max(ys):.1f}"
    )


def test_ui_plane_depth_position_stable(tmp_path: Path) -> None:
    """Chrome plane keeps its z=31 depth and camera-cancelled XY at any pose."""
    frames = list(
        _orchestrator(
            [_camera(z, px, py) for z, px, py in CAMERA_PROFILES]
        ).iter_frames(_scene(tmp_path, total_frames=len(CAMERA_PROFILES)))
    )
    for frame in frames:
        ui_plane = next(
            layer for layer in frame.layers if layer.layer_id == "photoshop-ui"
        )
        assert ui_plane.transform.position.z == UI_PLANE_Z
        # UI_PARALLAX_FACTOR == 0.0: plane tracks the camera pose exactly
        # (screen-fixed: no parallax lead/lag against the frame edges).
        assert ui_plane.transform.position.x == pytest.approx(frame.camera.position.x)
        assert ui_plane.transform.position.y == pytest.approx(frame.camera.position.y)
