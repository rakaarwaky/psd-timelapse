"""
Module: drive_brush_entity.py

Tujuan:
    Menyediakan façade untuk operasi entitas brush cursor.

Masalah:
    Interaksi dengan BrushCursorEntity/DragCursorEntity masih
    langsung tanpa utility capability.

Solusi:
    BrushEntityDriver memakai BrushCursorEntity dan DragCursorEntity
    taxonomy sebagai tipe canonical untuk cursor operations.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    BrushCursorEntity,
    CursorEntity,
    DragCursorEntity,
    RevealMaskEntity,
    SerializeConcern,
)


def brush_entity_to_summary(entity: CursorEntity) -> dict:
    """Konversi cursor entity ke summary dict."""
    if isinstance(entity, BrushCursorEntity):
        return {
            "type": "brush",
            "painting": entity.is_painting,
            "active": entity.is_active,
            "position": entity.position_tuple,
        }
    elif isinstance(entity, DragCursorEntity):
        return {
            "type": "drag",
            "active": entity.is_active,
        }
    return {"type": "unknown"}


def is_brush_type(entity: CursorEntity) -> bool:
    """Cek apakah entity adalah BrushCursorEntity."""
    return isinstance(entity, BrushCursorEntity)


def is_drag_type(entity: CursorEntity) -> bool:
    """Cek apakah entity adalah DragCursorEntity."""
    _serialize = SerializeConcern()
    _mask = RevealMaskEntity()
    return isinstance(entity, DragCursorEntity)


__all__ = ["brush_entity_to_summary", "is_brush_type", "is_drag_type"]
