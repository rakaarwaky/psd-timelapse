"""
Module: store_render_state.py

Tujuan:
    Menetapkan snapshot state render pada tiap tahap pipeline.

Masalah:
    State render saat ini tersebar di beberapa object lokal
    tanpa satu kontrak domain yang canonical.

Solusi:
    RenderStateStore memakai RenderState taxonomy sebagai
    kontrak tunggal untuk snapshot state layer di tiap frame.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderState,
    Vector2D,
)


def create_render_state(
    layer_id: str,
    x: float = 0.0,
    y: float = 0.0,
    opacity: float = 1.0,
    rotation: float = 0.0,
    z_index: int = 0,
) -> RenderState:
    """Buat RenderState taxonomy dari parameter mentah."""
    return RenderState(
        layer_id=layer_id,
        position=Vector2D(x, y),
        opacity=opacity,
        rotation=rotation,
        z_index=z_index,
    )


def is_visible_state(state: RenderState) -> bool:
    """Cek apakah state ini menghasilkan output yang visible."""
    return state.visible and state.opacity > 0.01


def interpolate_states(
    a: RenderState,
    b: RenderState,
    t: float,
) -> RenderState:
    """
    Interpolasi linear antara dua RenderState.
    t=0 → a, t=1 → b.
    """
    t = max(0.0, min(1.0, t))
    return RenderState(
        layer_id=a.layer_id,
        position=Vector2D(
            a.position.x + (b.position.x - a.position.x) * t,
            a.position.y + (b.position.y - a.position.y) * t,
        ),
        opacity=a.opacity + (b.opacity - a.opacity) * t,
        rotation=a.rotation + (b.rotation - a.rotation) * t,
        z_index=a.z_index,
        visible=a.visible,
    )


__all__ = ["create_render_state", "is_visible_state", "interpolate_states"]
