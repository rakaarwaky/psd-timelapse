"""Pure unit tests validating SceneFrame generation without GPU dependencies."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorOrchestrator,
)
from modules.compositor.src.capabilities_compositor_frame_composition import (
    CapabilitiesCompositorFrameComposition,
)
from modules.compositor.src.capabilities_compositor_runner import (
    CompositorCapability,
)
from modules.compositor.src.contract_compositor_aggregate import CompositorDependencies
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
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config


def _scene(tmp_path: Path, total_frames: int = 3) -> CompositedSceneVO:
    """Build a fully synthetic composited scene with no PSD or GPU involved."""
    output_size = (1080, 1920)
    document_rect = CanvasRect(left=0.0, top=0.0, right=1080.0, bottom=1400.0)
    mapping = CanvasMapping.from_scene_bounds(
        output_size=output_size,
        scene_size=(800, 600),
        scene_origin=(0, 0),
        document_rect=document_rect,
    )
    screen_transform = ScreenSpaceTransform.from_source_bounds(
        (0.0, 0.0, 800.0, 600.0),
        (0.0, 0.0, 1080.0, 1400.0),
    )
    plane = SceneLayer(
        layer_id="design-0",
        name="Design 0",
        kind=SceneLayerKind.DESIGN,
        texture_path=str(tmp_path / "unused.png"),
    )
    background = SceneLayer(
        layer_id="photoshop-workspace-background",
        name="Photoshop Workspace Background",
        kind=SceneLayerKind.CANVAS,
        texture_path=str(tmp_path / "background.png"),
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
        design_mockup_layers=(plane,),
        background_plane=background,
        canvas_plane=canvas,
        runtime_document_rect=(0, 0, 1080, 1400),
        doc_canvas_rect=document_rect,
        screen_transform=screen_transform,
        mapping=mapping,
        camera_distance=450.0,
        scene_fit_scale=mapping.scene_fit_scale,
        ui_scale=mapping.ui_scale,
        # canvas_scale/interaction_scale removed in deep-clean
    )


def _orchestrator(tmp_path: Path) -> CompositorOrchestrator:
    """Build an agent whose capabilities are protocol-shaped doubles."""
    design_mockup = MagicMock()
    design_mockup.generate_design_mockup.return_value = ()
    camera_projection = MagicMock()
    camera_projection.plane_scale_for_full_frame.return_value = 1.0
    camera_projection.compute_frame_camera_state.return_value = CameraState(
        position=Vector3(0.0, 0.0, 450.0), target=Vector3()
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
    return CompositorOrchestrator(
        capability=capability,
        run_planning=dependencies.run_planning,
        scene_assembly=dependencies.scene_assembly,
        frame_composition=dependencies.frame_composition,
        camera_projection=dependencies.camera_projection,
        design_mockup=dependencies.design_mockup,
        canvas_mapping=dependencies.canvas_mapping,
    )


def test_iter_frames_yields_monotonic_scene_frames(tmp_path: Path) -> None:
    orchestrator = _orchestrator(tmp_path)
    scene = _scene(tmp_path, total_frames=5)

    frames = list(orchestrator.iter_frames(scene))

    assert len(frames) == 5
    assert [frame.frame_index for frame in frames] == [0, 1, 2, 3, 4]
    assert all(isinstance(frame, SceneFrame) for frame in frames)
    assert all(frame.output_size == (1080, 1920) for frame in frames)


def test_iter_frames_keeps_static_planes_in_every_frame(tmp_path: Path) -> None:
    orchestrator = _orchestrator(tmp_path)
    scene = _scene(tmp_path, total_frames=2)

    frames = list(orchestrator.iter_frames(scene))

    for frame in frames:
        layer_ids = [layer.layer_id for layer in frame.layers]
        assert "photoshop-workspace-background" in layer_ids
        assert "document-canvas" in layer_ids
        assert "photoshop-ui" in layer_ids


def test_iter_frames_is_lazy_and_memory_bounded(tmp_path: Path) -> None:
    orchestrator = _orchestrator(tmp_path)
    scene = _scene(tmp_path, total_frames=1800)

    iterator = orchestrator.iter_frames(scene)

    first = next(iterator)
    assert first.frame_index == 0
    second = next(iterator)
    assert second.frame_index == 1


@pytest.mark.parametrize("total_frames,fps", [(0, 30.0), (5, 0.0)])
def test_scene_rejects_invalid_timeline(
    tmp_path: Path, total_frames: int, fps: float
) -> None:
    base = _scene(tmp_path)

    import dataclasses

    with pytest.raises(ValueError):
        dataclasses.replace(base, total_frames=total_frames, fps=fps)


def test_iter_frames_reuses_one_scene_camera_timeline(tmp_path: Path) -> None:
    """Every frame feeds the camera sampler THE SAME prebuilt timeline.

    The frame-composition capability builds the scene's ``CameraTimeline``
    once (identity-keyed on the scene's manifest list) and passes it to each
    per-frame camera sample instead of letting the sampler re-parse the
    manifest per frame.
    """
    orchestrator = _orchestrator(tmp_path)
    scene = _scene(tmp_path, total_frames=4)

    list(orchestrator.iter_frames(scene))

    camera_projection = orchestrator._frame_composition._camera_projection
    timelines = [
        call.kwargs.get("timeline")
        for call in camera_projection.compute_frame_camera_state.call_args_list
    ]
    assert len(timelines) == 4
    assert all(timeline is not None for timeline in timelines)
    assert all(timeline is timelines[0] for timeline in timelines)
