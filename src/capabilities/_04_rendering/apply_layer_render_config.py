"""
Module: apply_layer_render_config.py

Tujuan:
    Menstandarkan konfigurasi render per-layer sebelum frame production.

Masalah:
    Config render layer masih di-pass sebagai dict ad-hoc tanpa tipe domain.

Solusi:
    LayerRenderConfigApplicator memakai LayerRenderConfig taxonomy
    untuk memastikan setiap layer di-render dengan parameter konsisten.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    LayerRenderConfig,
)


def create_layer_render_config(
    output_dir: str,
    fps: int = 30,
    width: int = 1080,
    height: int = 1920,
    enable_video: bool = False,
) -> LayerRenderConfig:
    """Buat LayerRenderConfig taxonomy dari parameter mentah."""
    return LayerRenderConfig(
        output_dir=output_dir,
        fps=fps,
        canvas_width=width,
        canvas_height=height,
        enable_video=enable_video,
    )


def should_use_symlinks(config: LayerRenderConfig) -> bool:
    """Cek apakah config mengizinkan symlink untuk hold frames."""
    return config.use_symlinks_for_hold


def is_video_enabled(config: LayerRenderConfig) -> bool:
    """Cek apakah MP4 output per-layer diaktifkan."""
    return config.enable_video


__all__ = [
    "create_layer_render_config",
    "should_use_symlinks",
    "is_video_enabled",
]
