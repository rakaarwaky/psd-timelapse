"""
Module: animator_protocol.py

Protocol for Animation Controller.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/animator_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/animator_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `AnimatorProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/animator_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Any, Protocol

from src.core._01_taxonomy._01_value_objects._09_animation.timeline_action import (
    TimelineAction as Action,
)


class AnimatorProtocol(Protocol):
    """Protocol for Animation Controller."""

    def update(self, action: Action | None, progress: float) -> None: ...
    def get_layer_state(self, layer_id: str) -> Any: ...
