"""
Module: infrastructure_animator_base_reader.py
"""
from modules.shared.src.common.taxonomy_common_vo import Vector2
from modules.shared.src.animator.contract_animator_reader_port import AnimatorReaderPort
from .contract_animator_protocol import AnimatorEntityBase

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
    "AnimatorBaseReader",
]


class AnimatorBaseReader(AnimatorReaderPort):
    """Read-only accessor over an animator entity's playback state.

    Wraps the module-level reader helpers so callers can use a stable
    class-based API (kept for backwards compatibility with the package
    public surface).
    """

    def __init__(self, animator: AnimatorEntityBase) -> None:
        self.animator = animator

    def get_current_frame(self) -> int:
        return get_current_frame(self.animator)

    def get_total_frames(self) -> int:
        return get_total_frames(self.animator)

    def is_playing(self) -> bool:
        return is_playing(self.animator)

    def get_playback_progress(self) -> float:
        return get_playback_progress(self.animator)
