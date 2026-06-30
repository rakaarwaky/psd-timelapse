"""
Module: resolve_alignment.py

Tujuan:
    Menyatukan aturan alignment layer/viewport saat compositing.

Masalah:
    Perhitungan alignment masih tersebar di beberapa helper tanpa satu
    titik resolusi yang memakai kontrak domain alignment.

Solusi:
    AlignmentResolver menormalisasi permintaan alignment menjadi
    offset pixel konkret berdasarkan container dan content size,
    menggunakan Alignment value object dari taxonomy.
"""

from __future__ import annotations

from src.core._02_capabilities._03_compositor.compositor_protocol import (
    Alignment,
)


def resolve_alignment_offset(
    alignment: Alignment,
    container_width: float,
    container_height: float,
    content_width: float,
    content_height: float,
) -> tuple[float, float]:
    """
    Hitung offset (x, y) agar *content* ter-align di dalam *container*
    sesuai dengan enum ``Alignment``.

    Returns:
        Tuple (offset_x, offset_y) dalam pixel.
    """
    factor = alignment.factor
    available_x = container_width - content_width
    available_y = container_height - content_height

    offset_x = available_x * factor
    offset_y = available_y * factor

    return (offset_x, offset_y)


def resolve_alignment_from_string(raw: str) -> Alignment:
    """
    Normalisasi string input menjadi Alignment enum.
    Fallback ke CENTER jika tidak dikenali.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return Alignment(normalized.lower())
    except ValueError:
        try:
            return Alignment[normalized]
        except KeyError:
            return Alignment.CENTER


__all__ = ["resolve_alignment_offset", "resolve_alignment_from_string"]
