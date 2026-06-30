"""
Module: control_semantic_zoom.py

Tujuan:
    Memodelkan intent zoom berbasis konteks aksi.

Masalah:
    Zoom masih murni numeric tanpa semantic intent yang menjelaskan
    alasan zoom (focus, overview, detail).

Solusi:
    SemanticZoomController memakai SemanticZoomIntent taxonomy
    untuk menentukan perilaku kamera berdasarkan konteks aksi.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    SemanticZoomIntent,
)


def resolve_zoom_intent(raw: str) -> SemanticZoomIntent:
    """
    Normalisasi string input ke SemanticZoomIntent enum.
    Fallback ke default jika tidak dikenali.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return SemanticZoomIntent(normalized.lower())
    except ValueError:
        try:
            return SemanticZoomIntent[normalized]
        except KeyError:
            # Fallback ke member pertama
            return next(iter(SemanticZoomIntent))


def get_zoom_level(intent: SemanticZoomIntent) -> float:
    """
    Map SemanticZoomIntent ke zoom level numeric.
    """
    zoom_map = {}
    for member in SemanticZoomIntent:
        if "detail" in member.value:
            zoom_map[member] = 2.0
        elif "overview" in member.value:
            zoom_map[member] = 0.5
        else:
            zoom_map[member] = 1.0
    return zoom_map.get(intent, 1.0)


__all__ = ["resolve_zoom_intent", "get_zoom_level"]
