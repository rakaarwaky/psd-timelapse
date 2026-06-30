"""
Module: apply_quality_settings.py

Tujuan:
    Menstandarkan pengaturan kualitas render.

Masalah:
    Quality settings masih diolah manual tanpa memakai
    taxonomy entity QualitySettings.

Solusi:
    QualitySettingsApplicator memakai QualitySettings taxonomy
    untuk menyediakan query utility dan factory method.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    QualitySettings,
)


def create_quality_settings(
    preset: str = "medium",
    anti_aliasing: bool = True,
    motion_blur: bool = False,
) -> QualitySettings:
    """Buat QualitySettings dari parameter mentah."""

    preset_map = {
        "low": QualityPreset.LOW,
        "medium": QualityPreset.MEDIUM,
        "high": QualityPreset.HIGH,
    }
    quality = preset_map.get(preset.strip().lower(), QualityPreset.MEDIUM)

    return QualitySettings(
        quality_preset=quality,
        anti_aliasing=anti_aliasing,
        motion_blur=motion_blur,
    )


def has_motion_blur(settings: QualitySettings) -> bool:
    """Cek apakah motion blur diaktifkan."""
    return settings.motion_blur


def get_render_passes(settings: QualitySettings) -> int:
    """Ambil jumlah render passes."""
    return settings.render_passes


__all__ = ["create_quality_settings", "has_motion_blur", "get_render_passes"]
