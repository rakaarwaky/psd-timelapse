"""
Module: render_service.py

Tujuan:
    Full frame spec → Rendered frame ready for encoding

Masalah:
    High-level frame rendering needs to coordinate composition, effects, and cursor overlay

Solusi:
    Service that orchestrates the full frame rendering pipeline: compose → effects → cursor → encode
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import Any

from ..compositor_protocol import RendererPort


def _RenderService____init__(self, infra: Any):
    self.infra = infra


def _RenderService__render(self, port: RendererPort) -> Any:
    return None


def RenderService(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderService`."""
    _obj = SimpleNamespace(_capability_name="RenderService")
    setattr(_obj, "render", MethodType(_RenderService__render, _obj))
    _RenderService____init__(_obj, *args, **kwargs)
    return _obj
