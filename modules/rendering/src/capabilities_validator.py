"""
Module: validator.py

Tujuan:
    Menjaga kompatibilitas impor legacy untuk validator rendering service.

Masalah:
    Beberapa engine masih mengimpor `PreFlightValidator` dan
    `PipelineValidationError` dari path `_06_services.validator` yang
    sudah dipindahkan ke `_01_factories`.

Solusi:
    Menyediakan shim re-export agar kontrak impor lama tetap bekerja
    tanpa mengubah call site lama.
"""

from src.core._02_capabilities._04_rendering._02_factories import (
    PipelineValidationError,
    PreFlightValidator,
)

__all__ = ["PreFlightValidator", "PipelineValidationError"]

