"""
Module: capabilities_animator_base_reader.py
"""
from modules.shared.src.animator.contract_animator_reader_port import (
    AnimatorReaderPort as _port_animator_reader,
)
from modules.shared.src.animator.taxonomy_animator_domain_vo import AnimatorEntityBase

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


class AnimatorBaseReader(_port_animator_reader):
    """Read-only accessor over an animator entity's playback state.

    Wraps the module-level reader helpers so callers can use a stable
    class-based API (kept for backwards compatibility with the package
    public surface).
    """

    def __init__(self, animator: AnimatorEntityBase) -> None:
        self.animator = animator

    # [Public] Get the current playback frame of the animator
    def get_current_frame(self, animator: AnimatorEntityBase) -> int:
        return animator.current_frame

    # [Public] Get the total number of frames in the animator sequence
    def get_total_frames(self, animator: AnimatorEntityBase) -> int:
        return animator.total_frames

    # [Public] Check if the animator is currently playing
    def is_playing(self, animator: AnimatorEntityBase) -> bool:
        return animator.is_playing

    # [Public] Get normalized playback progress (0.0 to 1.0)
    def get_playback_progress(self, animator: AnimatorEntityBase) -> float:
        if animator.total_frames <= 0:
            return 0.0
        return animator.current_frame / animator.total_frames

__all__ = [
    "AnimatorBaseReader",
]
