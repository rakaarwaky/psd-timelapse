"""Unit tests for ScriptingAgent orchestrator.

Tests verify agent orchestration only - no business logic.
"""

import unittest
from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, BlendMode
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer


def _make_layer(
    layer_id: str = "l1",
    width: float = 100,
    height: float = 100,
    z_value: int = 0,
    visible: bool = True,
) -> VisualLayer:
    z_map = {-1: ZLayer.BOTTOM, 0: ZLayer.MIDDLE, 1: ZLayer.TOP, 2: ZLayer.TOPMOST}
    return VisualLayer(
        layer_id=LayerId(layer_id),
        name=LayerName(value=f"Layer {layer_id}"),
        z_layer=z_map.get(z_value, ZLayer.MIDDLE),
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=LayerOpacity(1.0 if visible else 0.0),
        visibility=LayerVisibility(is_visible=visible),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


if __name__ == "__main__":
    unittest.main()
