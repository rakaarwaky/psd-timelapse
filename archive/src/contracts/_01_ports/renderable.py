"""
Module: renderable.py

Backward-compatible re-export for renderable requirements spec.

Canonical implementation lives in:
    src.core._01_taxonomy._01_value_objects._05_psd.renderable_requirements

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_04_specs/renderable` sebagai bagian taxonomy pada area `_05_contracts/_04_specs`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_04_specs/renderable` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_04_specs`.

Solusi:
    Mendefinisikan `komponen taxonomy` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_04_specs/renderable.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from src.core._01_taxonomy._01_value_objects._05_psd.renderable_requirements import (
    CameraType,
    RenderableRequirements,
    SpecRenderable,
    TimelineCapability,
)

__all__ = [
    "SpecRenderable",
    "RenderableRequirements",
    "CameraType",
    "TimelineCapability",
]
