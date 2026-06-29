"""
Module: resolve_codec_profile.py

Tujuan:
    Menstandarkan profil codec untuk pipeline encode video.

Masalah:
    Konfigurasi codec masih dipetakan manual di adapter video
    tanpa kontrak domain terpusat.

Solusi:
    CodecProfileResolver memakai CodecConfig taxonomy sebagai
    input tunggal untuk encode pipeline.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CodecConfig,
)


def resolve_codec_profile(quality: str = "medium") -> CodecConfig:
    """
    Resolve quality preset ke CodecConfig taxonomy.
    Mendukung: 'high', 'medium', 'fast'.
    """
    if quality == "high":
        return CodecConfig.calculate_high_quality_mp4()
    elif quality == "fast":
        return CodecConfig.calculate_fast_mp4()
    return CodecConfig(codec_name="mpeg4", crf=23, preset="medium")


def codec_to_ffmpeg_args(config: CodecConfig) -> list[str]:
    """Konversi CodecConfig ke daftar argumen ffmpeg."""
    args = [
        "-c:v",
        config.codec_name,
        "-crf",
        str(config.crf),
        "-preset",
        config.preset,
        "-pix_fmt",
        config.pixel_format,
    ]
    if config.bitrate:
        args.extend(["-b:v", config.bitrate])
    for key, val in config.extra_args.items():
        args.extend([f"-{key}", str(val)])
    return args


__all__ = ["resolve_codec_profile", "codec_to_ffmpeg_args"]
