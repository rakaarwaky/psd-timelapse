"""
Module: src/bootstrap/_01_development/_04_mocks/Mock_Random.py

Tujuan:
    Komponen pendukung bootstrap layer.

Masalah:
    Logika inisialisasi yang tersegmentasi.

Solusi:
    Mengimplementasikan bagian spesifik dari proses startup atau operasional aplikasi.
"""

import random
from typing import Any
from src.core._01_taxonomy._05_contracts._01_ports.system.random_port import RandomPort


class SystemRandomAdapter(RandomPort):
    """
    Standard implementation of RandomPort using Python's random module.
    """

    def __init__(self, seed: Any = None):
        if seed is not None:
            random.seed(seed)

    def random(self) -> float:
        return random.random()

    def uniform(self, a: float, b: float) -> float:
        return random.uniform(a, b)

    def randint(self, a: int, b: int) -> int:
        return random.randint(a, b)
