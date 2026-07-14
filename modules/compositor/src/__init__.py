"""
Module: _03_compositor/_08_services/__init__.py

Tujuan:
    Entry point untuk Compositor: Manipulasi layer gambar, transformasi spasial, dan blending (Compositor).

Masalah:
    Akses terstruktur ke modul-modul internal.

Solusi:
    Mengekspor fungsi dan kelas utama dari sub-modul _08_services.
"""

from .capabilities_layer_service import LayerRetrievalService as LayerService
from .capabilities_cursor_data_renderer import render_cursor_data

__all__ = [
    "LayerService",
    "render_cursor_data",
]
