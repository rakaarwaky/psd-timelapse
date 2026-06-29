"""
Tujuan: Menyediakan deskripsi modul temporal pada capability animator.
Masalah: Helper deskripsi temporal berada di taxonomy sebagai fungsi utilitas runtime.
Solusi: Memindahkan helper deskripsi temporal ke capability animator untuk menjaga boundary taxonomy tetap lean.
"""

from __future__ import annotations


def describe_module() -> str:
    """Return a description of temporal engine capabilities for compatibility flows."""
    return """
    Temporal Engine Module
    ----------------------
    Provides core value objects and logic for time-based animation.

    Components:
    - Keyframes: Discrete points in time with values.
    - MotionPaths: Sequences of keyframes defining movement.
    - AnimationCurves: Mathematical property interpolation.
    - AnimationPlan: Orchestration of multiple paths.
    - TemporalState: Snapshot of the system at a specific time.
    """


__all__ = ["describe_module"]
