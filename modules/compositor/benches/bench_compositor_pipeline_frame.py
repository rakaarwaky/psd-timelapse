"""Benchmark full single-frame assembly across all 6 Compositor capabilities."""

from PIL import Image

from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.capabilities_design_mockup import (
    CapabilitiesDesignMockup,
)
from modules.compositor.src.capabilities_interaction_ui import (
    CapabilitiesInteractionUI,
)
from modules.compositor.src.capabilities_photoshop_ui import (
    CapabilitiesPhotoshopUI,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    Scale3,
    SceneFrame,
    SceneLayer,
    SceneLayerKind,
    SceneTransform,
    Vector3,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
    InteractionFrameContext,
    ScreenSpaceTransform,
)
from modules.compositor.src.taxonomy_design_mockup_vo import (
    DesignMockupFrameRequest,
)
from modules.compositor.src.utility_software_rasterizer import (
    render_scene_software,
)
from modules.compositor.src.utility_texture_registry import with_inline_pixels
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)

_OUTPUT = (1080, 1920)
_SCENE = (1254, 1298)
_ORIGIN = (145, 80)
_DOC_RECT = (60, 180, 960, 1680)

_MANIFEST_LAYERS = [
    {
        "id": "layer_0_0",
        "name": "mockup only hoodie",
        "animation_type": "none",
        "visible_range": [0, 285],
        "bounds": {"x": 145.0, "y": 80.0, "width": 1254.0, "height": 1298.0},
    },
    {
        "id": "layer_0_1",
        "name": "design left",
        "animation_type": "brush",
        "motion": "vertical",
        "source_direction": "top",
        "visible_range": [0, 90],
        "bounds": {"x": 160.0, "y": 756.0, "width": 130.0, "height": 284.0},
    },
    {
        "id": "layer_0_3",
        "name": "design center",
        "animation_type": "drag",
        "motion": "vertical",
        "source_direction": "bottom",
        "visible_range": [180, 285],
        "bounds": {"x": 406.0, "y": 482.0, "width": 746.0, "height": 674.0},
    },
]

_ANIMATOR_LAYERS = {
    "layer_0_0": {"motion_keyframes": []},
    "layer_0_1": {
        "brush_keyframes": [
            {"frame": f, "pressure": float(f) / 90.0, "size": 32.0, "opacity": 1.0}
            for f in range(91)
        ],
        "motion_keyframes": [
            {"frame": f, "x": 225.0, "y": 756.0 + f * 3.0, "opacity": 1.0}
            for f in range(91)
        ],
    },
    "layer_0_3": {
        "drag_keyframes": [
            {"frame": 180 + f, "x": 779.0, "y": 1800.0 - f * 10.0} for f in range(106)
        ],
        "motion_keyframes": [
            {"frame": 180 + f, "x": 779.0, "y": 1800.0 - f * 10.0, "opacity": 1.0}
            for f in range(106)
        ],
    },
}

_LAYER_IMAGES = {
    "mockup only hoodie": (
        (145, 80, 1399, 1378),
        Image.new("RGBA", (1254, 1298), (200, 180, 50, 255)),
    ),
    "design left": (
        (160, 756, 290, 1040),
        Image.new("RGBA", (130, 284), (255, 0, 0, 255)),
    ),
    "design center": (
        (406, 482, 1152, 1156),
        Image.new("RGBA", (746, 674), (0, 255, 0, 255)),
    ),
}

_SCREEN_TRANSFORM = ScreenSpaceTransform.from_source_bounds(
    (145, 80, 1399, 1378), _DOC_RECT, fit_factor=0.92
)


def test_bench_full_compositor_single_frame_pipeline(benchmark, tmp_path):
    """Benchmark full per-frame pipeline (Mapping + Design + UI + Projection + Rendering)."""
    canvas_mapping = CapabilitiesCanvasMapping()
    design_mockup = CapabilitiesDesignMockup()
    photoshop_ui = CapabilitiesPhotoshopUI()
    interaction_ui = CapabilitiesInteractionUI()
    frame_rasterizer = CapabilitiesFrameRasterizer(render_fn=render_scene_software)

    tex_dir = tmp_path / "e2e_textures"
    base_layers = design_mockup.map_layers(
        _LAYER_IMAGES, _MANIFEST_LAYERS, _SCENE, tex_dir, _ORIGIN
    )
    camera_state = CameraState(position=Vector3(0.0, 0.0, 1500.0), target=Vector3())
    background_image = Image.new("RGBA", _OUTPUT, (38, 38, 38, 255))
    document_canvas = Image.new("RGBA", _OUTPUT, (83, 83, 83, 255))

    def _render_full_frame():
        frame_mapping = canvas_mapping.build_canvas_mapping(
            _OUTPUT, _SCENE, _ORIGIN, CanvasRect(*_DOC_RECT)
        )
        design_planes = design_mockup.generate_design_mockup(
            DesignMockupFrameRequest(
                base_layers=base_layers,
                layer_images=_LAYER_IMAGES,
                manifest_layers=_MANIFEST_LAYERS,
                animator_layers=_ANIMATOR_LAYERS,
                frame_index=45,
                canvas_size=_SCENE,
                texture_dir=tex_dir,
                scene_origin=_ORIGIN,
                screen_transform=_SCREEN_TRANSFORM,
                camera_state=camera_state,
                output_size=_OUTPUT,
                mapping=frame_mapping,
            )
        )
        ui_shell, ui_rows = photoshop_ui.generate_photoshop_ui(
            _MANIFEST_LAYERS,
            _LAYER_IMAGES,
            45,
            _OUTPUT,
            CanvasRect(*_DOC_RECT),
            285,
        )
        interaction_context = InteractionFrameContext(
            output_size=_OUTPUT,
            layer_images=_LAYER_IMAGES,
            manifest_layers=_MANIFEST_LAYERS,
            animator_layers=_ANIMATOR_LAYERS,
            texture_dir=tex_dir,
            scene_size=_SCENE,
            scene_origin=_ORIGIN,
            document_rect=_DOC_RECT,
            screen_transform=_SCREEN_TRANSFORM,
            canvas_mapping=frame_mapping,
        )
        interaction_sprite = interaction_ui.generate_interaction_ui(
            interaction_context, 45
        )
        interaction_layers = []
        if interaction_sprite.cursor_image is not None:
            interaction_layers.append(
                SceneLayer(
                    layer_id="interaction-cursor",
                    name="Cursor Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=interaction_sprite.cursor_image,
                    transform=SceneTransform(
                        position=Vector3(0.0, 0.0, 100.0),
                        scale=Scale3(1.0, 1.0, 1.0),
                    ),
                    visible=True,
                )
            )
        if interaction_sprite.brush_image is not None:
            interaction_layers.append(
                SceneLayer(
                    layer_id="interaction-brush",
                    name="Brush Ring Sprite",
                    kind=SceneLayerKind.CURSOR,
                    texture_path="",
                    image_data=interaction_sprite.brush_image,
                    transform=SceneTransform(
                        position=Vector3(0.0, 0.0, 100.0),
                        scale=Scale3(1.0, 1.0, 1.0),
                    ),
                    visible=True,
                )
            )
        layers_tuple = (
            SceneLayer(
                layer_id="bg",
                name="Background",
                kind=SceneLayerKind.CANVAS,
                texture_path="",
                image_data=background_image,
                transform=SceneTransform(
                    position=Vector3(0.0, 0.0, -200.0), scale=Scale3(1.0, 1.0, 1.0)
                ),
                visible=True,
            ),
            SceneLayer(
                layer_id="canvas",
                name="Canvas",
                kind=SceneLayerKind.CANVAS,
                texture_path="",
                image_data=document_canvas,
                transform=SceneTransform(
                    position=Vector3(0.0, 0.0, -100.0), scale=Scale3(1.0, 1.0, 1.0)
                ),
                visible=True,
            ),
            *design_planes,
            SceneLayer(
                layer_id="ui",
                name="Photoshop UI",
                kind=SceneLayerKind.UI,
                texture_path="",
                image_data=ui_shell,
                transform=SceneTransform(
                    position=Vector3(0.0, 0.0, 31.0), scale=Scale3(1.0, 1.0, 1.0)
                ),
                visible=True,
                ui_composite=(ui_rows, (0, 0)) if ui_rows is not None else None,
            ),
            *interaction_layers,
        )
        scene_frame = SceneFrame(
            layers=tuple(with_inline_pixels(layers_tuple)),
            camera=camera_state,
            output_size=_OUTPUT,
            frame_index=45,
        )
        rendered_image = frame_rasterizer.rasterize(scene_frame)
        return rendered_image

    benchmark(_render_full_frame)
