"""
Module: _05_system/_07_departments/__init__.py

Tujuan:
    Entry point untuk System: Layanan pendukung inti, IO, integritas, dan orkestrasi internal (System).

Masalah:
    Akses terstruktur ke modul-modul internal.

Solusi:
    Mengekspor fungsi dan kelas utama dari sub-modul _07_departments.
"""

from .dept_analysis import Dept_Analysis

__all__ = ["Dept_Analysis"]
