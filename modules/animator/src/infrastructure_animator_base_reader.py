"""
Module: infrastructure_animator_base_reader.py
"""

from .contract_animator_protocol import (
    AnimatorEntityBase,
    entity,
)

"""
Module: read_animator_base.py

Tujuan:
    Menyediakan utility akses AnimatorEntityBase taxonomy.

Masalah:
    PropertyAnimatorEntityBase belum dimapped menjadi utility capability
    tersentral.

Solusi:
    AnimatorBaseReader memakai AnimatorEntityBase taxonomy untuk
    menyediakan query utility pada state animator.
"""




def get_current_frame(animator: AnimatorEntityBase) -> int:
    """Ambil frame saat ini dari animator entity."""
    return animator.current_frame


def get_total_frames(animator: AnimatorEntityBase) -> int:
    """Ambil total frame dari animator entity."""
    return animator.total_frames


def is_playing(animator: AnimatorEntityBase) -> bool:
    """Cek apakah animator sedang playing."""
    return animator.is_playing


def get_playback_progress(animator: AnimatorEntityBase) -> float:
    """Hitung progress playback (0.0 - 1.0)."""
    if animator.total_frames <= 0:
        return 0.0
    return animator.current_frame / animator.total_frames


__all__ = [
    "get_current_frame",
    "get_total_frames",
    "is_playing",
    "get_playback_progress",
]
