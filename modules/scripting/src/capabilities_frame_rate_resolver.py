"""
Module: resolve_frame_rate.py

Tujuan:
    Menstandarkan FPS timeline dan output video di scripting dan rendering.

Masalah:
    FPS masih diturunkan dari config mentah tanpa guard domain yang kuat,
    berisiko menimbulkan timing drift antar capability.

Solusi:
    FrameRateResolver memetakan input FPS ke FrameRate taxonomy dan
    menyediakan konversi frame ↔ detik untuk planning dan rendering.
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    FrameRate,
)


def resolve_frame_rate(fps: int) -> FrameRate:
    """
    Bungkus raw FPS int ke FrameRate taxonomy.
    Minimum 1 fps.
    """
    return FrameRate(fps=max(1, fps))


def resolve_preset(preset: str) -> FrameRate:
    """
    Resolve preset string ke FrameRate taxonomy.
    Mendukung: 'film' (24), 'pal' (25), 'ntsc' (30), 'smooth' (60).
    Default: ntsc (30).
    """

    presets = {
        "film": 24,
        "pal": 25,
        "ntsc": 30,
        "smooth": 60,
    }
    fps = presets.get(preset.strip().lower(), 30)
    return FrameRate(fps=fps)


def calculate_to_seconds(frame_count: int, rate: FrameRate) -> float:
    """Konversi jumlah frame ke durasi dalam detik."""
    return rate.duration_for_frames(frame_count)


def calculate_to_frames(duration: float, rate: FrameRate) -> int:
    """Konversi durasi detik ke jumlah frame."""
    return rate.frames_for_duration(duration)


__all__ = [
    "resolve_frame_rate",
    "resolve_preset",
    "calculate_to_seconds",
    "calculate_to_frames",
]
