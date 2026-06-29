"""
Module: ease_in_out.py

Tujuan:
    Linear t → Ease-in-out t (slow start+end, fast middle)

Masalah:
    Abrupt starts and stops look unnatural for most animations

Solusi:
    Applies smoothstep: ease_in_out(t) = 3t² - 2t³ for natural acceleration and deceleration
"""

from src.core._02_capabilities._02_animator.animator_protocol import (
    CONSTANT_0_5,
)


def ease_in_out(t: float) -> float:
    """Smooth ease-into-out (cubic)."""
    if t < CONSTANT_0_5:
        return 4 * t * t * t
    return 1 - pow(-2 * t + 2, 3) / 2
