"""Unit tests for the scene-assembly capability behind ``prepare_scene``."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from modules.compositor.src.capabilities_compositor_scene_assembly import (
    CapabilitiesCompositorSceneAssembly,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DEFAULT_CAMERA_DISTANCE,
    DOCUMENT_SAFE_INSET_PX,
)
from modules.compositor.src.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
    SceneLayoutVO,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneLayer,
    SceneLayerKind,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasMapping,
    CanvasRect,
    ScreenSpaceTransform,
)
from modules.compositor.src.utility_scene_geometry import (
    document_viewport_rect,
)
from modules.compositor.src.utility_texture_registry import peek_texture
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config

CONFIG = PsdToMp4Config(width=1080, height=1920)
DOCUMENT_RECT = document_viewport_rect((CONFIG.width, CONFIG.height))
LAYER_IMAGES = {"Shirt": ((0, 0, 700, 900), object())}
SCRIPTING_LAYERS = [{"id": "layer-0", "name": "Shirt", "animation_type": "drag"}]


def _paths(tmp_path: Path) -> CompositorRunPathsVO:
    """Build the path carrier one reserved run works against."""
    scene_tex_dir = tmp_path / "scene-textures"
    scene_tex_dir.mkdir(parents=True, exist_ok=True)
    return CompositorRunPathsVO(
        source_path=tmp_path / "sycan.psd",
        work_dir=tmp_path,
        scene_tex_dir=scene_tex_dir,
        scripting_manifest_path=tmp_path / "scripting-manifest-sycan.json",
        animator_manifest_path=tmp_path / "animator-manifest-sycan.json",
    )


def _manifests() -> CompositorManifestsVO:
    return CompositorManifestsVO(
        scripting_layers=list(SCRIPTING_LAYERS),
        animator_layers={"layer-0": {"visible_range": [0, 90]}},
        declared_total_frames=90,
        declared_fps=30.0,
    )


def _plane(layer_id: str = "design-0") -> SceneLayer:
    return SceneLayer(
        layer_id=layer_id,
        name=layer_id,
        kind=SceneLayerKind.DESIGN,
        texture_path=f"{layer_id}.png",
    )


def _design_mockup() -> MagicMock:
    design_mockup = MagicMock()
    design_mockup.load_psd_root_layers.return_value = LAYER_IMAGES
    design_mockup.infer_scene_space.return_value = ((800, 600), (10, 20))
    design_mockup.map_layers.return_value = [_plane()]
    design_mockup.adaptive_safe_zone_transform.return_value = (
        ScreenSpaceTransform.from_source_bounds(
            (0.0, 0.0, 800.0, 600.0),
            (
                float(DOCUMENT_RECT[0]),
                float(DOCUMENT_RECT[1]),
                float(DOCUMENT_RECT[2]),
                float(DOCUMENT_RECT[3]),
            ),
        )
    )
    return design_mockup


def _canvas_mapping() -> MagicMock:
    canvas_mapping = MagicMock()
    canvas_mapping.build_canvas_mapping.return_value = CanvasMapping.from_scene_bounds(
        output_size=(CONFIG.width, CONFIG.height),
        scene_size=(800, 600),
        scene_origin=(10, 20),
        document_rect=CanvasRect(*DOCUMENT_RECT),
    )
    return canvas_mapping


def _capability() -> tuple[MagicMock, MagicMock, CapabilitiesCompositorSceneAssembly]:
    design_mockup = _design_mockup()
    canvas_mapping = _canvas_mapping()
    return (
        design_mockup,
        canvas_mapping,
        CapabilitiesCompositorSceneAssembly(
            design_mockup=design_mockup, canvas_mapping=canvas_mapping
        ),
    )


def test_resolve_layout_maps_layers_into_the_reserved_texture_folder(
    tmp_path: Path,
) -> None:
    """The run's texture folder, not the work directory, receives mapped layers."""
    design_mockup, _, capability = _capability()
    paths = _paths(tmp_path)

    layout = capability.resolve_layout(paths, _manifests(), CONFIG)

    design_mockup.map_layers.assert_called_once_with(
        LAYER_IMAGES,
        SCRIPTING_LAYERS,
        (800, 600),
        paths.scene_tex_dir,
        (10, 20),
    )
    assert isinstance(layout, SceneLayoutVO)
    assert layout.layer_images is LAYER_IMAGES
    assert layout.canvas_size == (800, 600)
    assert layout.scene_origin == (10, 20)
    assert layout.design_mockup_layers == (_plane(),)
    assert layout.runtime_document_rect == DOCUMENT_RECT


def test_resolve_layout_fits_the_safe_zone_inside_the_inset_document(
    tmp_path: Path,
) -> None:
    """The safe-zone transform keeps DOCUMENT_SAFE_INSET_PX off every edge."""
    design_mockup, canvas_mapping, capability = _capability()

    layout = capability.resolve_layout(_paths(tmp_path), _manifests(), CONFIG)

    transform_call = design_mockup.adaptive_safe_zone_transform.call_args
    document_safe = transform_call.args[4]
    assert document_safe == (
        float(DOCUMENT_RECT[0] + DOCUMENT_SAFE_INSET_PX),
        float(DOCUMENT_RECT[1] + DOCUMENT_SAFE_INSET_PX),
        float(DOCUMENT_RECT[2] - DOCUMENT_SAFE_INSET_PX),
        float(DOCUMENT_RECT[3] - DOCUMENT_SAFE_INSET_PX),
    )
    assert transform_call.args[5] == (
        float(DOCUMENT_RECT[0]),
        float(DOCUMENT_RECT[1]),
        float(DOCUMENT_RECT[2]),
        float(DOCUMENT_RECT[3]),
    )
    assert layout.screen_transform is (
        design_mockup.adaptive_safe_zone_transform.return_value
    )
    assert canvas_mapping.build_canvas_mapping.call_args.args[:3] == (
        (CONFIG.width, CONFIG.height),
        (800, 600),
        (10, 20),
    )
    assert canvas_mapping.build_canvas_mapping.call_args.kwargs["document_rect"] == (
        CanvasRect(*DOCUMENT_RECT)
    )


def test_assemble_scene_wires_paths_manifests_and_layout(
    tmp_path: Path,
) -> None:
    """The scene VO carries the run products the frame stream later reads."""
    _, canvas_mapping, capability = _capability()
    paths = _paths(tmp_path)
    manifests = _manifests()
    layout = capability.resolve_layout(paths, manifests, CONFIG)

    scene = capability.assemble_scene(
        paths,
        manifests,
        CompositorTimingVO(total_frames=90, fps=30.0),
        layout,
        CONFIG,
    )

    assert scene.source_path == paths.source_path
    assert scene.scripting_manifest_path == paths.scripting_manifest_path
    assert scene.animator_manifest_path == paths.animator_manifest_path
    assert scene.total_frames == 90
    assert scene.fps == 30.0
    assert scene.output_size == (CONFIG.width, CONFIG.height)
    assert scene.scene_tex_dir == paths.scene_tex_dir
    assert scene.manifest_layers == SCRIPTING_LAYERS
    assert scene.animator_layers == manifests.animator_layers
    assert scene.design_mockup_layers == layout.design_mockup_layers
    assert scene.runtime_document_rect == DOCUMENT_RECT
    assert scene.doc_canvas_rect == CanvasRect(*DOCUMENT_RECT)
    assert scene.mapping is canvas_mapping.build_canvas_mapping.return_value
    assert scene.camera_distance == DEFAULT_CAMERA_DISTANCE
    assert scene.ui_scale == scene.mapping.ui_scale
    assert scene.scene_fit_scale == scene.mapping.scene_fit_scale


def test_assemble_scene_persists_both_static_planes(tmp_path: Path) -> None:
    """The background and document-canvas planes are rendered and registered."""
    _, _, capability = _capability()
    paths = _paths(tmp_path)
    layout = capability.resolve_layout(paths, _manifests(), CONFIG)

    scene = capability.assemble_scene(
        paths,
        _manifests(),
        CompositorTimingVO(total_frames=90, fps=30.0),
        layout,
        CONFIG,
    )

    assert scene.background_plane.layer_id == "workspace-background"
    assert scene.canvas_plane.layer_id == "document-canvas"
    for plane in (scene.background_plane, scene.canvas_plane):
        assert Path(plane.texture_path).is_file()
        assert Path(plane.texture_path).parent == paths.scene_tex_dir
        assert peek_texture(plane.texture_path) is not None


def test_assemble_scene_rejects_an_empty_timeline(tmp_path: Path) -> None:
    """A run without frames never becomes a scene the renderer could stream."""
    _, _, capability = _capability()
    paths = _paths(tmp_path)
    layout = capability.resolve_layout(paths, _manifests(), CONFIG)

    with pytest.raises(ValueError, match="positive frame count"):
        capability.assemble_scene(
            paths,
            _manifests(),
            CompositorTimingVO(total_frames=0, fps=30.0),
            layout,
            CONFIG,
        )


@pytest.mark.parametrize(
    ("background", "expected_rgba"),
    [
        (None, (0, 0, 0, 255)),
        ("black", (0, 0, 0, 255)),
        ("white", (255, 255, 255, 255)),
        ("gray", (38, 38, 38, 255)),
    ],
)
def test_assemble_scene_workspace_background_color(
    tmp_path: Path,
    background: str | None,
    expected_rgba: tuple[int, int, int, int],
) -> None:
    """Workspace background defaults to black and honors black/white/gray presets."""
    _, _, capability = _capability()
    paths = _paths(tmp_path)
    config = (
        CONFIG
        if background is None
        else PsdToMp4Config(width=1080, height=1920, background=background)
    )
    layout = capability.resolve_layout(paths, _manifests(), config)

    scene = capability.assemble_scene(
        paths,
        _manifests(),
        CompositorTimingVO(total_frames=90, fps=30.0),
        layout,
        config,
    )

    bg_image = scene.background_plane.image_data
    assert bg_image is not None
    assert bg_image.getpixel((0, 0)) == expected_rgba
    canvas_image = scene.canvas_plane.image_data
    assert canvas_image is not None
    assert canvas_image.getpixel((0, 0)) == expected_rgba
