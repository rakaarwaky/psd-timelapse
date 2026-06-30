"""
Module: pillow_constants_adapter.py

Tujuan:
    Wrapper kompatibilitas untuk import legacy konstanta UI.

Masalah:
    Kebutuhan akses konstanta dari lokasi file lama.

Solusi:
    Mengekspor ulang konstanta dari Concern_Pillow_Constants.
"""
# Compatibility adapter for legacy imports of UI constants
# Re-exports the constants expected by other compositor components.

from .Concern_Pillow_Constants import (
    HEADER_HEIGHT,
    LAYERS_PANEL_HEIGHT,
    LEFT_TOOLBAR_WIDTH,
    RIGHT_TOOLBAR_WIDTH,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    PSColors,
    ICONS_DIR,
)

__all__ = [
    "HEADER_HEIGHT",
    "LAYERS_PANEL_HEIGHT",
    "LEFT_TOOLBAR_WIDTH",
    "RIGHT_TOOLBAR_WIDTH",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
    "PSColors",
    "ICONS_DIR",
]
