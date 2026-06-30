"""
Module: register_tool_type.py

Tujuan:
    Menstandarkan tipe tool saat menghasilkan path aksi.

Masalah:
    Mapping tool masih string literal lintas modul,
    tanpa enum domain yang konsisten.

Solusi:
    ToolTypeRegistry memakai ToolType taxonomy untuk
    mengidentifikasi dan mengkategorikan tool yang aktif.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    ToolType,
)


def resolve_tool_type(raw: str) -> ToolType:
    """
    Normalisasi string input ke ToolType enum.
    Fallback ke DEFAULT_CURSOR.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return ToolType(normalized.lower())
    except ValueError:
        try:
            return ToolType[normalized]
        except KeyError:
            return ToolType.DEFAULT_CURSOR


def is_painting_tool(tool: ToolType) -> bool:
    """Cek apakah tool termasuk painting tools."""
    return tool.is_painting_tool


def is_retouching_tool(tool: ToolType) -> bool:
    """Cek apakah tool termasuk retouching tools."""
    return tool.is_retouching_tool


def get_default_brush_tool() -> ToolType:
    """Kembalikan tool brush default."""
    return ToolType.BRUSH


__all__ = [
    "resolve_tool_type",
    "is_painting_tool",
    "is_retouching_tool",
    "get_default_brush_tool",
]
