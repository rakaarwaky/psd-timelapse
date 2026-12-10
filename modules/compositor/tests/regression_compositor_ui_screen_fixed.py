"""Regression: Photoshop chrome and artwork inhabit one camera-projected world.

The z=31 shell keeps one canonical world transform. It receives no independent
parallax, zoom coupling, or per-frame camera compensation: the same view and
projection matrices that move the artwork supply all visible shell motion.

These tests project the composited ``photoshop-ui`` quad through the exact
rasterizer matrices across zoom in {1.0, 1.5, 2.5} and pan in
{-200, 0, +200} world units.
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
from modules.compositor.src.capabilities_compositor_runner import (
    CompositorCapability,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
    CompositedSceneVO,
    ScreenSpaceTransform,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    InteractionSpriteVO,
    layer_model_matrix,
    look_at,
    perspective,
)
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config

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
    from PIL import Image
    photoshop_ui.generate_photoshop_ui.return_value = (
        Image.new("RGBA", (4, 4), (0, 0, 0, 0)),
        None,
    )
    interaction_ui = MagicMock()
    interaction_ui.generate_interaction_ui.return_value = InteractionSpriteVO()
    dependencies = CompositorDependencies(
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
    capability = CompositorCapability(
        scripting=dependencies.scripting,
        animator=dependencies.animator,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        config=dependencies.config,
    )
    return CompositorOrchestrator(
        capability=capability,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        camera_projection=dependencies.camera_projection,
        design_mockup=dependencies.design_mockup,
        canvas_mapping=dependencies.canvas_mapping,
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
def test_ui_chrome_is_world_attached_and_projected_by_camera(
    tmp_path: Path, zoom: float, pan_x: float, pan_y: float
) -> None:
    """Chrome keeps one world pose while camera projection supplies all motion."""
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

    assert ui_plane.transform.position == Vector3(0.0, 0.0, UI_PLANE_Z)
    projected_center_x = (min(xs) + max(xs)) / 2.0
    projected_center_y = (min(ys) + max(ys)) / 2.0
    if pan_x:
        assert projected_center_x != pytest.approx(width / 2.0)
    if pan_y:
        assert projected_center_y != pytest.approx(height / 2.0)
    if zoom > 1.0:
        assert max(xs) - min(xs) > width
        assert max(ys) - min(ys) > height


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
        assert ui_plane.transform.position.x == 0.0
        assert ui_plane.transform.position.y == 0.0
