"""
Module: cursor_service.py

Tujuan:
    Frame state + cursor type → Positioned cursor overlay

Masalah:
    Cursor must switch between types (brush, drag, select) and track position per frame

Solusi:
    Coordinates cursor type selection and positioning based on current action type
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import Any

from ..compositor_protocol import (
    BrushCursorPosFn,
    BrushToolFactoryProtocol,
    CursorStyle,
)


def _CursorService____init__(self, *args, **kwargs):
    pass


def _CursorService__get_cursor_pos(self, fn: BrushCursorPosFn) -> Any:
    return None


def _CursorService__create_brush(
    self, factory: BrushToolFactoryProtocol, style: CursorStyle
) -> Any:
    return None


def CursorService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `CursorService`."""
    _obj = SimpleNamespace(_capability_name="CursorService")
    setattr(_obj, "get_cursor_pos", MethodType(_CursorService__get_cursor_pos, _obj))
    setattr(_obj, "create_brush", MethodType(_CursorService__create_brush, _obj))
    _CursorService____init__(_obj, *args, **kwargs)
    return _obj
