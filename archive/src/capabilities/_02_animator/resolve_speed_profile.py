"""
Module: resolve_speed_profile.py

Tujuan:
    Menetapkan kontrak kecepatan animasi dan scrub timeline.

Masalah:
    Kecepatan gerak masih memakai float mentah yang rawan salah unit
    dan tanpa preset domain yang konsisten.

Solusi:
    SpeedProfileResolver memetakan input mentah ke Speed value object
    taxonomy dan menyediakan preset (slow, normal, fast) serta
    utilitas perhitungan jarak-per-waktu.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Speed,
)


def resolve_speed(pixels_per_second: float) -> Speed:
    """Bungkus float mentah menjadi Speed taxonomy."""
    if pixels_per_second < 0:
        pixels_per_second = 0.0
    return Speed(pixels_per_second=pixels_per_second)


def resolve_speed_preset(preset: str) -> Speed:
    """
    Resolve preset string ke Speed taxonomy.
    Mendukung: 'slow', 'normal', 'fast', 'zero'.
    Default: normal.
    """
    presets = {
        "zero": Speed.zero,
        "slow": Speed.slow,
        "normal": Speed.normal,
        "fast": Speed.fast,
    }
    factory = presets.get(preset.strip().lower(), Speed.normal)
    return factory()


def calculate_travel_distance(speed: Speed, duration_seconds: float) -> float:
    """Hitung jarak tempuh dalam pixel berdasarkan speed dan durasi."""
    return speed.distance_in_time(duration_seconds)


__all__ = ["resolve_speed", "resolve_speed_preset", "calculate_travel_distance"]
