"""
Module: build_output_spec.py

Tujuan:
    Menstandarkan spesifikasi output render.

Masalah:
    Output spec masih dibentuk ad-hoc di pipeline tanpa memakai
    taxonomy entity OutputSpec.

Solusi:
    OutputSpecBuilder memakai OutputSpec taxonomy sebagai tipe
    canonical untuk spesifikasi output render.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    FilePath,
    OutputSpec,
)


def build_output_spec(
    output_path: str,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    duration: float = 10.0,
    format: str = "mp4",
) -> OutputSpec:
    """Buat OutputSpec taxonomy dari parameter mentah."""
    total_frames = int(duration * fps)
    return OutputSpec(
        path=FilePath(value=output_path),
        width=width,
        height=height,
        fps=fps,
        duration=duration,
        total_frames=total_frames,
        output_path=output_path,
        format=format,
    )


def get_total_frames(spec: OutputSpec) -> int:
    """Ambil total frames dari spec."""
    return spec.total_frames


def get_output_format(spec: OutputSpec) -> str:
    """Ambil format output dari spec."""
    return spec.format


__all__ = ["build_output_spec", "get_total_frames", "get_output_format"]
