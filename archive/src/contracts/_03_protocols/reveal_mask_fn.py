"""
Module: reveal_mask_fn.py

Protocol for revealing masks.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/reveal_mask_fn` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/reveal_mask_fn` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `RevealMaskFn` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/reveal_mask_fn.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol


class RevealMaskFn(Protocol):
    def __call__(self, img: Any, progress: float) -> Any: ...
