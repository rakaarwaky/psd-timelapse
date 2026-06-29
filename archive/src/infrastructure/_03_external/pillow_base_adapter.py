"""
Module: pillow_base_adapter.py

Tujuan:
    Wrapper kompatibilitas untuk import legacy BaseRenderer.

Masalah:
    Perubahan struktur folder internal modul kompositor dapat memutus dependensi file lama.

Solusi:
    Mengekspor ulang simbol-simbol dari Concern_Pillow_Base untuk dukungan backward compatibility.
"""
# Compatibility adapter for legacy imports
# This module provides the symbols expected by other compositor components.
# It re-exports the BaseRenderer class and the import flags from the actual
# implementation file ``Concern_Pillow_Base.py``.

from .Concern_Pillow_Base import BaseRenderer, HAS_PILLOW, HAS_MDI

__all__ = ["BaseRenderer", "HAS_PILLOW", "HAS_MDI"]
