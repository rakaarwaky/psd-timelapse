"""Regression tests preventing Photoshop UI canvas sizing and camera scaling mismatches."""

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
from modules.compositor.src.root_compositor_container import CompositorContainer
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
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
from modules.compositor.src.utility_software_rasterizer import (
    render_scene_software,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config


def test_ui_scale_matches_perspective_projection_exact_1to1() -> None:
    """Ensure output-plane world scale projects exactly 1:1 on 1080x1920 viewport."""
    mapping = CanvasMapping.from_scene_bounds(
        output_size=(1080, 1920),
        scene_size=(1254, 1298),
        scene_origin=(0, 0),
    )
    camera = CameraState(
        position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
        focal_length=52.0,
    )
    plane_z = 31.0
    scale = mapping.output_plane_world_scale(camera, plane_z=plane_z)

    # Compute projected pixel height on screen for a 1920px texture
    depth = camera.position.z - plane_z
    focal = camera.focal_length / 18.0
    pixels_per_world_unit = (focal * 1920.0) / (2.0 * depth)
    projected_height = 1920.0 * scale * pixels_per_world_unit

    # Must be exactly 1920 pixels (1:1 pixel mapping, avoiding 1.82x scaling blowout)
    assert projected_height == pytest.approx(1920.0, rel=1e-5)
    assert scale == pytest.approx(mapping.ui_scale, rel=1e-5)


def test_orchestrator_locks_ui_and_interaction_planes_to_camera(
    tmp_path: Path,
) -> None:
    """Ensure scene frames lock UI, canvas, and cursor planes to camera position and depth scale."""
    output_size = (1080, 1920)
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
    scene = CompositedSceneVO(
        source_path=tmp_path / "input.psd",
        scripting_manifest_path=tmp_path / "scripting.json",
        animator_manifest_path=tmp_path / "animator.json",
        total_frames=3,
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
        camera_distance=DEFAULT_CAMERA_DISTANCE,
        scene_fit_scale=mapping.scene_fit_scale,
        ui_scale=mapping.ui_scale,
        canvas_scale=mapping.output_plane_world_scale(plane_z=-100.0),
        interaction_scale=mapping.output_plane_world_scale(plane_z=100.0),
    )

    design_mockup = MagicMock()
    design_mockup.generate_design_mockup.return_value = ()
    camera_projection = MagicMock()
    camera_projection.plane_scale_for_full_frame.return_value = 1.0
    camera_projection.compute_frame_camera_state.return_value = CameraState(
        position=Vector3(0.0, 0.0, DEFAULT_CAMERA_DISTANCE), target=Vector3()
    )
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
        config=PsdToMp4Config(width=1080, height=1920),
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
    orchestrator = CompositorOrchestrator(
        capability=capability,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        camera_projection=dependencies.camera_projection,
        design_mockup=dependencies.design_mockup,
        canvas_mapping=dependencies.canvas_mapping,
    )

    frames = list(orchestrator.iter_frames(scene))
    assert len(frames) == 3

    for frame in frames:
        layer_map = {layer.layer_id: layer for layer in frame.layers}
        ui_plane = layer_map["photoshop-ui"]
        canvas_plane = layer_map["document-canvas"]
        cursor_plane = layer_map["interaction-overlay"]

        from modules.compositor.src.taxonomy_compositor_constant import (
            UI_OVERSCAN_MARGIN,
        )

        # UI and document canvas retain canonical world transforms. The live
        # frame camera alone supplies their visible pan and zoom.
        assert ui_plane.transform.position == Vector3(0.0, 0.0, 31.0)
        expected_ui_scale = (
            mapping.output_plane_world_scale(plane_z=31.0) * UI_OVERSCAN_MARGIN
        )
        assert ui_plane.transform.scale.x == pytest.approx(expected_ui_scale)

        assert canvas_plane.transform.position == Vector3(0.0, 0.0, -100.0)
        expected_canvas_scale = mapping.output_plane_world_scale(plane_z=-100.0)
        assert canvas_plane.transform.scale.x == pytest.approx(expected_canvas_scale)

        # Interaction plane must follow camera position and have correct world scale at z=100.0
        assert cursor_plane.transform.position.x == frame.camera.position.x
        assert cursor_plane.transform.position.y == frame.camera.position.y
        assert cursor_plane.transform.position.z == 100.0
        expected_cursor_scale = mapping.output_plane_world_scale(
            frame.camera, plane_z=100.0
        )
        assert cursor_plane.transform.scale.x == pytest.approx(expected_cursor_scale)


def test_rasterized_ui_shell_retains_header_and_layers_panel_within_viewport(
    tmp_path: Path,
) -> None:
    """Integration regression test: rasterized frame contains visible header and bottom panels."""
    fixture_psd = Path("fixtures/sycan-front-shirt.psd")
    if not fixture_psd.is_file():
        pytest.skip("Fixture PSD not found")

    container = CompositorContainer()
    compositor = container.orchestrator
    scene = compositor.prepare_scene(fixture_psd, tmp_path / "work")

    # Render frame 0
    frame_0 = next(compositor.iter_frames(scene))
    rendered_image = render_scene_software(frame_0)

    assert rendered_image.size == (1080, 1920)

    pixels = np.asarray(rendered_image)

    # Header region (top 60 pixels) must have non-zero UI elements (Menu, Ps logo)
    header_crop = pixels[0:60, :, :3]
    assert np.any(header_crop != header_crop[0, 0])

    # Bottom layers panel region (y in 1400..1900) must have non-zero UI elements
    bottom_crop = pixels[1400:1900, :, :3]
    assert np.any(bottom_crop != bottom_crop[0, 0])
