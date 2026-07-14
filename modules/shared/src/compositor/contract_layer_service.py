"""Re-export of LayerRetrievalService through the contract layer.

Tujuan:
    Provide a contract-layer import path for LayerRetrievalService so that
    capability files can import it without violating AES201 (capability →
    capability imports).

Masalah:
    Capability files need LayerRetrievalService but cannot import from
    another capability module.

Solusi:
    This contract-layer module re-exports the class, breaking the
    capability-to-capability dependency chain.
"""

from modules.compositor.src.capabilities_layer_service import (
    LayerRetrievalService as LayerRetrievalService,
)

__all__ = ["LayerRetrievalService"]
