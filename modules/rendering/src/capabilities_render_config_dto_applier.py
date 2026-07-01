"""
Module: apply_render_config_dto.py

Tujuan:
    Menstandarkan pemakaian RenderConfigDTO dari taxonomy.

Masalah:
    DTO render config masih diakses langsung dari taxonomy
    tanpa utility capability yang tersentral.

Solusi:
    RenderConfigDTOApplicator memakai RenderConfigDTO taxonomy
    untuk menyediakan query dan validasi di capability layer.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    RenderConfigDTO,
    RenderQuality,
)


def resolve_render_quality(raw: str) -> RenderQuality:
    """
    Normalisasi string ke RenderQuality enum.
    Fallback ke MEDIUM.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return RenderQuality(normalized.lower())
    except ValueError:
        try:
            return RenderQuality[normalized]
        except KeyError:
            return RenderQuality.MEDIUM


def config_dto_to_summary(config: RenderConfigDTO) -> dict:
    """Konversi RenderConfigDTO ke summary dict."""
    return {
        "quality": config.quality.value
        if hasattr(config.quality, "value")
        else str(config.quality),
    }


__all__ = ["resolve_render_quality", "config_dto_to_summary"]
