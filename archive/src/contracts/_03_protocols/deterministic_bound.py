"""
Module: deterministic_bound.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_04_specs/deterministic_bound` sebagai bagian taxonomy pada area `_05_contracts/_04_specs`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_04_specs/deterministic_bound` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_04_specs`.

Solusi:
    Mendefinisikan `RenderLoopConfig, DeterministicBoundGuard` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_04_specs/deterministic_bound.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderLoopConfig:
    """Configuration for deterministic render loop."""

    total_frames: int
    frame_rate: float
    timeout_seconds: int = 60
    kill_switch_enabled: bool = True
    deterministic: bool = True


class DeterministicBoundGuard:
    """
    Contract for ensuring deterministic execution within resource bounds.
    """

    def __init__(self, config: RenderLoopConfig):
        self.config = config
