"""
Module: ui_overlay_protocol.py

Tujuan:
    Define protocol for UI overlay rendering components in the rendering pipeline.

Masalah:
    UI elements (toolbars, layers panel, headers) need standardized interface
    for consistent rendering across different renderer implementations.

Solusi:
    Provide UIOverlayProtocol with methods for drawing toolbar, layers panel, and header.
"""

from typing import Any, List, Protocol, runtime_checkable


@runtime_checkable
class UIOverlayProtocol(Protocol):
    """Protocol for components that can render UI overlays."""

    def draw_toolbar(
        self, frame: Any, image_processor: Any, active_tool: str = "move"
    ) -> Any:
        """Draw side toolbars on the frame."""
        ...

    def draw_layers_panel(
        self, frame: Any, image_processor: Any, layers: List[Any], active_layer_idx: int
    ) -> Any:
        """Draw the layers panel on the frame."""
        ...

    def draw_header(self, frame: Any, image_processor: Any, project_name: str) -> Any:
        """Draw the application header/top bar."""
        ...
