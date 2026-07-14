"""
Module: compositor_module.py

Tujuan:
    Config → Initialized compositor instance

Masalah:
    Compositor needs proper initialization with ports and configuration

Solusi:
    Factory module that creates and configures the compositor with required adapters
"""

from collections.abc import Callable
from types import SimpleNamespace
from typing import Any

from modules.shared.src.compositor.contract_composition_functions import compose_from_render_states, compose_psd_content
from modules.shared.src.compositor.contract_layer_service import LayerRetrievalService
from modules.shared.src.animator.taxonomy_animator_domain_vo import RenderState, ViewportEntity
from modules.shared.src.common.contract_adapter_port import ImageProcessingPort
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import LayerEntity
from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity


class FrameCompositor:
    """Configurable compositor that creates and configures composition with required adapters."""

    # [Public] Constructor — entry point for creating a compositor instance
    def __init__(
        self,
        world: WorldEntity,
        viewport: ViewportEntity,
        image_processor: ImageProcessingPort | None = None,
        dependencies: Any = None,
        cursor_style=None,
    ) -> None:
        self.world = world
        self.viewport = viewport
        self.image_processor = image_processor
        self.layer_service = LayerRetrievalService()
        self.cursor_style = cursor_style
        self.dependencies = dependencies or SimpleNamespace(
            mask_generator_fn=None, path_generator_fn=None,
            brush_tool_factory_fn=None, draw_brush_cursor_ui_fn=None,
            draw_drag_cursor_ui_fn=None, brush_cursor_entity=None,
            drag_cursor_entity=None, get_brush_cursor_pos_fn=None,
        )

    # [Public] Main orchestration entry — standard compose method expected by render engines
    def compose(self, layer_states: dict[str, Any]) -> Any:
        """Standard compose method expected by render engines."""

        def find_layer(lid: str) -> LayerEntity | None:
            if not hasattr(self.world, "scene") or not self.world.scene:
                return None
            for layer in self.world.scene.calculate_iterate_all():
                if str(layer.id) == lid:
                    return layer
            return None

        return self.compose_psd_content(layer_states, find_layer)

    # [Helper] Delegates to PSDContentComposer for PSD layer composition
    def compose_psd_content(
        self,
        layer_states: dict[str, Any],
        find_layer_func,
        current_time: float | None = None,
        timeline_actions: list[Any] | None = None,
    ) -> Any:
        return compose_psd_content(
            layer_states=layer_states,
            find_layer_func=find_layer_func,
            layer_service=self.layer_service,
            width=self.world.width,
            height=self.world.height,
            document=self.world.document,
            image_processor=self.image_processor,
            mask_generator_fn=self.dependencies.mask_generator_fn,
            path_generator_fn=self.dependencies.path_generator_fn,
            brush_tool_factory_fn=self.dependencies.brush_tool_factory_fn,
            draw_brush_cursor_ui_fn=self.dependencies.draw_brush_cursor_ui_fn,
            draw_drag_cursor_ui_fn=self.dependencies.draw_drag_cursor_ui_fn,
            brush_cursor_entity=self.dependencies.brush_cursor_entity,
            drag_cursor_entity=self.dependencies.drag_cursor_entity,
            current_time=current_time,
            timeline_actions=timeline_actions,
        )

    # [Helper] Velocity map composition (API compat; returns None)
    def compose_velocity_map(
        self,
        layer_states: dict[str, Any],
        find_layer_func: Callable[[str], LayerEntity | None],
    ) -> Any:
        # NOTE: compose_velocity_map standalone function was removed from active code.
        # This method is kept for API compatibility; returns None when no implementation exists.
        return None

    # [Helper] Compose from pre-built render states
    def compose_from_render_states(
        self,
        states: list[RenderState],
        find_layer_func: Callable[[str], LayerEntity | None],
    ) -> Any:
        return compose_from_render_states(
            states=states,
            find_layer_func=find_layer_func,
            layer_service=self.layer_service,
            width=self.world.width,
            height=self.world.height,
            image_processor=self.image_processor,
            document=self.world.document,
            apply_reveal_mask_fn=self.dependencies.mask_generator_fn,
            get_brush_cursor_pos_fn=self.dependencies.get_brush_cursor_pos_fn,
            draw_brush_cursor_ui_fn=self.dependencies.draw_brush_cursor_ui_fn,
        )
