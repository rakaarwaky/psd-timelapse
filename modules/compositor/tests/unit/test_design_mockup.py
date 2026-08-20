"""Tests for PSD layer to 2.5D scene mapping."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

from modules.compositor.src.capabilities_design_mockup import CapabilitiesDesignMockup
from modules.shared.src.compositor.taxonomy_compositor_vo import SceneLayerKind


def _builder() -> CapabilitiesDesignMockup:
    """Create the capability with protocol-shaped collaborators."""
    return CapabilitiesDesignMockup(
        canvas_mapping=MagicMock(),
        camera_projection=MagicMock(),
    )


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

    design_mockup_layers = _builder().map_layers(
        layers,
        manifest,
        (200, 300),
        tmp_path,
        (0, 0),
    )

    assert [layer.layer_id for layer in design_mockup_layers] == [
        "layer_0_0",
        "layer_0_3",
    ]
    assert design_mockup_layers[0].kind is SceneLayerKind.MOCKUP
    assert design_mockup_layers[1].kind is SceneLayerKind.DESIGN
    assert design_mockup_layers[1].transform.position.x == 0.0
    assert design_mockup_layers[1].transform.position.y == 30.0
    assert design_mockup_layers[0].transform.position.z < design_mockup_layers[1].transform.position.z
    assert Path(design_mockup_layers[1].texture_path).is_file()


def test_infer_scene_space_uses_native_bounds() -> None:
    builder = _builder()
    layers = {
        "back": ((-20, 10, 80, 110), object()),
        "front": ((40, -30, 160, 90), object()),
    }

    size, origin = builder.infer_scene_space(layers)

    assert size == (180, 140)
    assert origin == (-20, -30)

    with pytest.raises(ValueError, match="without extracted layers"):
        builder.infer_scene_space({})
