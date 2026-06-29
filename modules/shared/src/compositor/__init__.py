"""
Module: shared.compositor

Tujuan:
    Menyediakan shared types untuk compositor feature (events, contracts).

Masalah:
    Compositor types perlu diakses oleh module compositor dan module lain.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder compositor.
"""

from .taxonomy_compositor_event import (
    CompositingStartedEvent,
    FrameCompositedEvent,
    BlendModeAppliedEvent,
    CursorOverlayAddedEvent,
    CompositingCompletedEvent,
    CompositingFailedEvent,
)
from .contract_compositor_protocol import *
from .contract_ui_overlay_protocol import *
from .contract_reveal_mask_fn import *
from .contract_path_generator_protocol import *
from .contract_mask_generator_protocol import *
from .contract_brush_tool_factory_protocol import *
from .contract_draw_cursor_ui_fn import *
from .contract_draw_cursor_icon_fn import *
from .contract_brush_cursor_pos_fn import *

__all__ = [
    "CompositingStartedEvent",
    "FrameCompositedEvent",
    "BlendModeAppliedEvent",
    "CursorOverlayAddedEvent",
    "CompositingCompletedEvent",
    "CompositingFailedEvent",
]
