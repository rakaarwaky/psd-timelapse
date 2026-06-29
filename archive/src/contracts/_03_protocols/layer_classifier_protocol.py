"""
Module: layer_classifier_protocol.py

Protocol for classifying layers.

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_03_protocols/layer_classifier_protocol` sebagai bagian taxonomy pada area `_05_contracts/_03_protocols`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_03_protocols/layer_classifier_protocol` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_03_protocols`.

Solusi:
    Mendefinisikan `LayerClassifierProtocol` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_03_protocols/layer_classifier_protocol.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable

from src.core._01_taxonomy._01_value_objects._06_narrative.classification_result import (
    ClassificationResult,
)
from src.core._01_taxonomy._02_entities._03_layer import LayerEntity


@runtime_checkable
class LayerClassifierProtocol(Protocol):
    """Protocol for classifying layers."""

    def __call__(self, layer: LayerEntity) -> ClassificationResult: ...
