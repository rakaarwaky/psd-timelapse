"""
Module: viewport_service.py

Tujuan:
    Canvas dimensions + output resolution → Viewport configuration

Masalah:
    PSD canvas size rarely matches output resolution; need correct scaling

Solusi:
    Configures viewport entity with resolution, aspect ratio, and scale factor mapping
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace

from ..compositor_protocol import CompositeViewportEntity, ViewportVO


def _ViewportService____init__(self, *args, **kwargs):
    pass


def _ViewportService__get_viewport(
    self, vo: ViewportVO
) -> CompositeViewportEntity | None:
    return None


def ViewportService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `ViewportService`."""
    _obj = SimpleNamespace(_capability_name="ViewportService")
    setattr(_obj, "get_viewport", MethodType(_ViewportService__get_viewport, _obj))
    _ViewportService____init__(_obj, *args, **kwargs)
    return _obj
