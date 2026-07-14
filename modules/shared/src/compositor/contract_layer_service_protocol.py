"""Contract protocol for LayerRetrievalService interface.

Tujuan:
    Decouple compositor capabilities from each other by providing a
    contract-layer protocol that declares the public surface of
    LayerRetrievalService.

Masalah:
    Capability files import LayerRetrievalService from another
    capability module (capability -> capability import).

Solusi:
    Minimal Protocol in the contract layer matching the actual
    methods used by consumers.
"""

from __future__ import annotations

from typing import Any, Protocol


class LayerServiceProtocol(Protocol):
    """Protocol matching LayerRetrievalService's public interface."""

    def get_layer_image(self, layer: Any) -> Any | None: ...

    def clear_cache(self) -> None: ...
