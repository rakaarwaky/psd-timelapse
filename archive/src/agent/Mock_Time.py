"""
Module: src/bootstrap/_01_development/_04_mocks/Mock_Time.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

import time
from typing import Any
from src.core._01_taxonomy._05_contracts._01_ports.system.time_port import TimePort


class SystemTimeAdapter(TimePort):
    """
    Standard implementation of TimePort using Python's time module.
    Located in mocks/adapters for now, but could be promoted to infrastructure.
    """

    def time(self) -> float:
        return time.time()

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)
