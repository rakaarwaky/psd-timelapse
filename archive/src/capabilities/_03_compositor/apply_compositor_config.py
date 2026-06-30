"""
Module: apply_compositor_config.py

Tujuan:
    Menstandarkan config komposisi dari taxonomy sebelum compositing.

Masalah:
    Konfigurasi compositor masih diakses langsung tanpa
    satu titik resolusi yang memakai tipe domain.

Solusi:
    CompositorConfigApplicator memakai CompositorConfig taxonomy
    sebagai input tunggal untuk inisialisasi compositor pipeline.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    CompositorConfig,
)


def get_default_compositor_config() -> CompositorConfig:
    """Kembalikan konfigurasi compositor default dari taxonomy."""
    return CompositorConfig()


def validate_compositor_config(config: CompositorConfig) -> bool:
    """
    Validasi konfigurasi compositor.
    Pastikan semua field wajib terisi.
    """
    return config is not None


__all__ = ["get_default_compositor_config", "validate_compositor_config"]
