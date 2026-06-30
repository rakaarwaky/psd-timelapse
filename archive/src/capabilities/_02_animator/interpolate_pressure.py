"""
Module: interpolate_pressure.py

Tujuan:
    Menangkap data tekanan stylus untuk natural stroke simulation.

Masalah:
    Fitur pressure belum masuk ke animator pipeline, stroke
    masih menggunakan ketebalan konstan.

Solusi:
    PressureInterpolationService memakai Pressure taxonomy untuk
    menghitung variasi ketebalan brush berdasarkan tekanan stylus.
"""

from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Pressure,
)


def interpolate_brush_size(
    pressure: Pressure,
    min_size: float = 1.0,
    max_size: float = 50.0,
) -> float:
    """
    Hitung ukuran brush berdasarkan tekanan stylus.
    Linear interpolation antara min_size dan max_size.
    """
    return pressure.apply_linear(min_size, max_size)


def apply_pressure_curve(
    pressure: Pressure,
    gamma: float = 1.5,
) -> float:
    """
    Terapkan kurva tekanan (gamma correction).
    gamma > 1.0: lebih sensitif di tekanan tinggi.
    gamma < 1.0: lebih sensitif di tekanan rendah.
    """
    return pressure.apply_curve(gamma)


def create_pressure_from_raw(raw: float) -> Pressure:
    """Bungkus float mentah ke Pressure taxonomy (auto-clamped 0-1)."""
    return Pressure(value=raw)


__all__ = [
    "interpolate_brush_size",
    "apply_pressure_curve",
    "create_pressure_from_raw",
]
