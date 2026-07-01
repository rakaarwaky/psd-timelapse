"""
Module: read_render_base.py

Tujuan:
    Menyediakan utility akses RenderConfigEntityBase taxonomy.

Masalah:
    Konfigurasi render base entity belum dimapped ke utility capability.

Solusi:
    RenderBaseReader memakai RenderConfigEntityBase taxonomy untuk
    query utility pada konfigurasi render.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderConfigEntityBase,
)


def is_gpu_enabled(config: RenderConfigEntityBase) -> bool:
    """Cek apakah rendering menggunakan GPU."""
    return config.use_gpu


def get_thread_limit(config: RenderConfigEntityBase) -> int:
    """Ambil batas thread. Default ke 4 jika tidak diset."""
    return config.max_threads or 4


def get_memory_limit_mb(config: RenderConfigEntityBase) -> int:
    """Ambil batas memori (MB). Default ke 2048 jika tidak diset."""
    return config.memory_limit_mb or 2048


def render_config_to_summary(config: RenderConfigEntityBase) -> dict:
    """Konversi RenderConfigEntityBase ke summary dict."""
    return {
        "gpu": config.use_gpu,
        "threads": config.max_threads,
        "memory_mb": config.memory_limit_mb,
        "codec": config.codec_config.codec_name,
        "format": config.output.format,
    }


__all__ = [
    "is_gpu_enabled",
    "get_thread_limit",
    "get_memory_limit_mb",
    "render_config_to_summary",
]
