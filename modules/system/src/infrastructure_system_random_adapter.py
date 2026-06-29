"""
Module: Adapter_SystemRandom.py

Tujuan:
    Implementasi RandomPort menggunakan modul random standar Python.

Masalah:
    Domain memerlukan generator angka acak untuk efek visual atau identitas unik sementara.

Solusi:
    Adapter_SystemRandom menyediakan wrapper untuk random.randint, random.choice, dan seed management.
"""

import random
from collections.abc import Sequence
from typing import Any, TypeVar

from src.infrastructure._03_external.external_protocol import RandomPort

T = TypeVar("T")


class Adapter_SystemRandom(RandomPort):
    """Standard random implementation using Python's random module."""

    def __init__(self, seed: int | None = None):
        self._random = random.Random(seed)

    def choice(self, sequence: Sequence[T]) -> T:
        return self._random.choice(sequence)

    def uniform(self, a: float, b: float) -> float:
        return self._random.uniform(a, b)

    def randint(self, a: int, b: int) -> int:
        return self._random.randint(a, b)

    def shuffle(self, sequence: list[Any]) -> None:
        self._random.shuffle(sequence)

    def set_seed(self, seed: int) -> None:
        self._random.seed(seed)
