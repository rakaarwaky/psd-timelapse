"""Tests for PSD layer to 2.5D scene mapping."""

from pathlib import Path

from PIL import Image

from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.shared.src.compositor.taxonomy_scene_camera_vo import SceneLayerKind


def test_mapper_preserves_manifest_order_and_native_centers(tmp_path: Path) -> None:
    source = Image.new("RGBA", (40, 20), (255, 0, 0, 255))
    mockup = Image.new("RGBA", (200, 300), (80, 80, 80, 255))
    layers = {
        "mockup only hoodie": ((0, 0, 200, 300), mockup),
        "design center": ((80, 100, 120, 140), source),
    }
    manifest = [
        {"id": "layer_0_0", "name": "mockup only hoodie", "animation_type": "none"},
        {"id": "layer_0_3", "name": "design center", "animation_type": "drag"},
    ]

    design_mockup_layers = DesignMockupBuilder.map_layers(layers, manifest, (200, 300), tmp_path)

    assert [layer.layer_id for layer in design_mockup_layers] == ["layer_0_0", "layer_0_3"]
    assert design_mockup_layers[0].kind is SceneLayerKind.MOCKUP
    assert design_mockup_layers[1].kind is SceneLayerKind.DESIGN
    assert design_mockup_layers[1].transform.position.x == 0.0
    assert design_mockup_layers[1].transform.position.y == 30.0
    assert design_mockup_layers[0].transform.position.z < design_mockup_layers[1].transform.position.z
    assert Path(design_mockup_layers[1].texture_path).is_file()

    animator = {
        "layer_0_0": {"motion_keyframes": [{"frame": 0, "x": 100.0, "y": 150.0, "opacity": 1.0}]},
        "layer_0_3": {
            "motion_keyframes": [
                {"frame": 0, "x": 960.0, "y": 1580.0, "opacity": 1.0},
                {"frame": 10, "x": 960.0, "y": 540.0, "opacity": 1.0},
            ]
        },
    }
    before = DesignMockupBuilder.map_frame(design_mockup_layers, [{**item, "visible_range": [10, 20]} if item["id"] == "layer_0_3" else {**item, "visible_range": [0, 20]} for item in manifest], animator, 5, (200, 300))
    after = DesignMockupBuilder.map_frame(design_mockup_layers, [{**item, "visible_range": [10, 20]} if item["id"] == "layer_0_3" else {**item, "visible_range": [0, 20]} for item in manifest], animator, 10, (200, 300))

    assert before[1].visible is False
    assert after[1].visible is True
    assert after[1].transform.position.x == 0.0
    assert after[1].transform.position.y == 30.0

    brush_manifest = [
        {"id": "layer_0_0", "name": "mockup only hoodie", "animation_type": "none", "visible_range": [0, 20]},
        {"id": "layer_0_3", "name": "design center", "animation_type": "brush", "motion": "vertical", "source_direction": "top", "visible_range": [0, 20], "clip_duration": 1.0},
    ]
    brush_animator = {
        "layer_0_0": {"motion_keyframes": [{"frame": 0, "x": 100.0, "y": 150.0, "opacity": 1.0}]},
        "layer_0_3": {
            "motion_keyframes": [{"frame": 0, "x": 100.0, "y": 120.0, "opacity": 1.0}],
            "brush_keyframes": [{"frame": 0, "pressure": 0.0}, {"frame": 10, "pressure": 0.5}],
        },
    }
    revealed_design_mockup_layers = DesignMockupBuilder.map_frame_with_reveals(design_mockup_layers, layers, brush_manifest, brush_animator, 10, (200, 300), tmp_path / "frames")
    reveal = Image.open(revealed_design_mockup_layers[1].texture_path)
    alpha_values = list(reveal.getchannel("A").getdata())
    assert 0 in alpha_values
    assert 0 < max(alpha_values) <= 255


def test_completed_design_mockup_layer_holds_final_visibility(tmp_path: Path) -> None:
    image = Image.new("RGBA", (20, 20), (255, 0, 0, 255))
    mockup = Image.new("RGBA", (40, 40), (80, 80, 80, 255))
    layers = {
        "mockup only hoodie": ((0, 0, 40, 40), mockup),
        "design left": ((10, 10, 30, 30), image),
    }
    manifest = [
        {"id": "layer_0_0", "name": "mockup only hoodie", "animation_type": "none", "visible_range": [0, 9]},
        {"id": "layer_0_1", "name": "design left", "animation_type": "drag", "visible_range": [2, 4]},
    ]
    animator = {
        "layer_0_0": {"motion_keyframes": [{"frame": 0, "x": 960.0, "y": 540.0, "opacity": 1.0}]},
        "layer_0_1": {"motion_keyframes": [{"frame": 2, "x": 960.0, "y": 540.0, "opacity": 1.0}]},
    }

    base_layers = DesignMockupBuilder.map_layers(layers, manifest, (40, 40), tmp_path)
    completed = DesignMockupBuilder.map_frame(base_layers, manifest, animator, 9, (40, 40))

    assert completed[1].visible is True

    bounded_manifest = [
        {**manifest[0], "hold_after_animation": False},
        {**manifest[1], "hold_after_animation": False},
    ]
    bounded = DesignMockupBuilder.map_frame(base_layers, bounded_manifest, animator, 9, (40, 40))

    assert bounded[1].visible is False


def test_anchor_layers_preserves_order_depth_and_relative_offsets() -> None:
    from modules.shared.src.compositor.taxonomy_scene_camera_vo import SceneLayer, SceneTransform, Vector3

    layers = (
        SceneLayer(
            layer_id="mockup",
            name="mockup",
            kind=SceneLayerKind.MOCKUP,
            texture_path="mockup.png",
            transform=SceneTransform(position=Vector3(0.0, 0.0, 0.0)),
        ),
        SceneLayer(
            layer_id="design",
            name="design",
            kind=SceneLayerKind.DESIGN,
            texture_path="design.png",
            transform=SceneTransform(position=Vector3(10.0, -20.0, 10.0)),
        ),
    )

    anchored = DesignMockupBuilder.anchor_layers(
        layers,
        {0.0: Vector3(100.0, 200.0, 0.0), 10.0: Vector3(110.0, 210.0, 10.0)},
    )

    assert [layer.layer_id for layer in anchored] == ["mockup", "design"]
    assert anchored[0].transform.position == Vector3(100.0, 200.0, 0.0)
    assert anchored[1].transform.position == Vector3(120.0, 190.0, 10.0)
