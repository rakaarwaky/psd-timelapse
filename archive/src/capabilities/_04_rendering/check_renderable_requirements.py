"""
Module: check_renderable_requirements.py

Tujuan:
    Menstandarkan validasi renderable spec sebelum render.

Masalah:
    Persyaratan renderable masih dicek manual tanpa mengacu
    pada taxonomy contract spec.

Solusi:
    RenderableChecker memakai SpecRenderable dan RenderableRequirements
    taxonomy untuk memvalidasi kesiapan render.
"""

from __future__ import annotations

from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CameraType,
    TimelineCapability,
)


def resolve_camera_type(raw: str) -> CameraType:
    """
    Normalisasi string ke CameraType enum.
    Fallback ke member pertama.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return CameraType(normalized.lower())
    except ValueError:
        try:
            return CameraType[normalized]
        except KeyError:
            return next(iter(CameraType))


def resolve_timeline_capability(raw: str) -> TimelineCapability:
    """
    Normalisasi string ke TimelineCapability enum.
    Fallback ke member pertama.
    """
    normalized = raw.strip().upper().replace("-", "_").replace(" ", "_")
    try:
        return TimelineCapability(normalized.lower())
    except ValueError:
        try:
            return TimelineCapability[normalized]
        except KeyError:
            return next(iter(TimelineCapability))


__all__ = ["resolve_camera_type", "resolve_timeline_capability"]
