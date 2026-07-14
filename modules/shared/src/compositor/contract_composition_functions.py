"""Contract protocols for composition function references.

Tujuan:
    Decouple compositor module from individual capability modules by
    providing contract-layer callable protocols for the two composition
    functions that FrameCompositor delegates to.

Masalah:
    capabilities_compositor_module.py imports compose_from_render_states
    and compose_psd_content from other capability modules
    (capability -> capability import).

Solusi:
    Minimal Protocol stubs in the contract layer so consumers can
    reference the callable interface without importing from capabilities.
"""

from __future__ import annotations

from typing import Any, Callable, Protocol


class CompositionFunctionsProtocol(Protocol):
    """Protocol for the composition function references used by FrameCompositor."""

    def compose_from_render_states(
        self,
        states: list[Any],
        find_layer_func: Any,
        layer_service: Any,
        width: int,
        height: int,
        image_processor: Any,
        document: Any | None = None,
        apply_reveal_mask_fn: Any = None,
        get_brush_cursor_pos_fn: Any = None,
        draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
    ) -> Any: ...

    def compose_psd_content(
        self,
        layer_states: dict[str, Any],
        find_layer_func: Callable[[str], Any],
        layer_service: Any,
        width: int,
        height: int,
        document: Any | None = None,
        image_processor: Any = None,
        mask_generator_fn: Any = None,
        path_generator_fn: Any = None,
        brush_tool_factory_fn: Any = None,
        draw_brush_cursor_ui_fn: Callable[[Any, float, float, float], None] | None = None,
        draw_drag_cursor_ui_fn: Callable[[Any, float, float], None] | None = None,
        brush_cursor_entity: Any = None,
        drag_cursor_entity: Any = None,
        current_time: float | None = None,
        timeline_actions: list[Any] | None = None,
    ) -> Any: ...
