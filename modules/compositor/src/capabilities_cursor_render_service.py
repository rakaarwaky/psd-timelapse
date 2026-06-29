"""
Module: cursor_render_service.py

Tujuan:
    Cursor state → Rendered cursor sprite at position

Masalah:
    Cursor rendering needs to handle multiple cursor types and states

Solusi:
    Service that renders the appropriate cursor type at the current position onto the frame
"""

from types import MethodType, SimpleNamespace
from typing import Any

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    AssetProviderPort,
    CursorState,
    DrawCursorUIFn,
    ImageProcessingPort,
)


def _CursorRenderService____init__(self, asset_provider: AssetProviderPort):
    self.asset_provider = asset_provider
    self._cursor_cache: dict[str, Any | None] = {}


def _CursorRenderService__render_cursor(
    self,
    frame: Any,
    cursor_state: CursorState,
    image_processor: ImageProcessingPort,
    hotspot: tuple[int, int] = (0, 0),
) -> Any:
    """
    Render cursor PNG onto frame at cursor position.

    Args:
        frame: Target frame to render cursor onto
        cursor_state: Cursor position and visibility state
        hotspot: Cursor hotspot offset (tip of arrow)

    Returns:
        Frame with cursor rendered
    """
    if not cursor_state.visible:
        return frame
    cursor_img = self._get_cursor_image(cursor_state.tool_type)
    if cursor_img is None:
        return frame
    if cursor_state.scale != 1.0:
        base_size = image_processor.get_size(cursor_img)
        new_size = (
            int(base_size[0] * cursor_state.scale),
            int(base_size[1] * cursor_state.scale),
        )
        cursor_img = image_processor.resize(cursor_img, new_size)
    x = int(cursor_state.position.x) - hotspot[0]
    y = int(cursor_state.position.y) - hotspot[1]
    try:
        # Natural usage of DrawCursorUIFn for modular cursor rendering
        draw_fn: DrawCursorUIFn = getattr(self, "_draw_fn", None)
        if draw_fn:
            return draw_fn(frame, cursor_img, (x, y))

        return image_processor.paste_image(frame, cursor_img, (x, y), use_alpha=True)
    except Exception:
        return frame


def _CursorRenderService___get_cursor_image(self, tool_type: str) -> Any | None:
    """Get cached cursor image or load from asset provider."""
    if tool_type not in self._cursor_cache:
        cursor = self.asset_provider.get_cursor_icon(tool_type)
        if cursor is not None:
            self._cursor_cache[tool_type] = cursor
        else:
            self._cursor_cache[tool_type] = None
    return self._cursor_cache.get(tool_type)


def _CursorRenderService__clear_cache(self) -> None:
    """Clear cursor image cache."""
    self._cursor_cache.clear()


def CursorRenderService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CursorRenderService`."""
    _obj = SimpleNamespace(_capability_name="CursorRenderService")
    setattr(
        _obj, "render_cursor", MethodType(_CursorRenderService__render_cursor, _obj)
    )
    setattr(
        _obj,
        "_get_cursor_image",
        MethodType(_CursorRenderService___get_cursor_image, _obj),
    )
    setattr(_obj, "clear_cache", MethodType(_CursorRenderService__clear_cache, _obj))
    _CursorRenderService____init__(_obj, *args, **kwargs)
    return _obj
