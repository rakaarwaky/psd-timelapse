"""
Module: domain_imports.py

Tujuan:
    Menyediakan unified import surface untuk semua domain types (entities, ports, capabilities) yang digunakan di seluruh test suite.

Masalah:
    Test file yang import langsung dari src level tertentu menjadi brittle terhadap refactoring dan pemindahan modul.

Solusi:
    Mengekspor semua domain types yang sering digunakan (LayerEntity, AnimationPlan, dll) dari satu modul sehingga test hanya perlu import dari sini.
"""

from src.bootstrap._03_testing.test_bootstrap import *
