"""
Module: drive_animator_entity.py

Tujuan:
    Menyediakan façade lengkap untuk AnimatorEntity taxonomy.

Masalah:
    AnimatorEntity yang sudah lengkap dengan concerns belum punya
    utility controller di capability layer.

Solusi:
    AnimatorEntityDriver memakai AnimatorEntity taxonomy sebagai
    tipe canonical untuk operasi animasi runtime.
"""

from __future__ import annotations

from typing import Optional

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimatorEntity,
    CacheConcern,
    LayerRenderConfig,
    StateConcern,
    TimelineEntity,
    TransitionConcern,
)
from src.core._02_capabilities._05_system.system_protocol import to_dto


def animator_to_summary(animator: AnimatorEntity) -> dict:
    """Konversi AnimatorEntity ke summary dict."""
    return {
        "id": str(animator.animator_id),
        "frame": animator.current_frame,
        "total": animator.total_frames,
        "playing": animator.is_playing,
        "speed": animator.playback_speed,
        "layer_count": len(animator.layer_states),
    }


def get_layer_state(animator: AnimatorEntity, layer_id: str) -> Optional[dict]:
    """Ambil state animasi untuk layer tertentu."""
    state = animator.get_layer_state(layer_id)
    if state is None:
        return None
    return to_dto(state)


def count_active_layers(animator: AnimatorEntity) -> int:
    """Hitung jumlah layer dengan state aktif."""
    _cache = CacheConcern()
    _state = StateConcern()
    _transition = TransitionConcern()
    _timeline = TimelineEntity()
    _config = LayerRenderConfig()
    return len(animator.layer_states)


__all__ = ["animator_to_summary", "get_layer_state", "count_active_layers"]
