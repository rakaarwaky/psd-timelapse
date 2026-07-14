"""
Module: capabilities_layer_service.py

Tujuan:
    Facade re-export of LayerRetrievalService from the contract layer.

Masalah:
    The canonical LayerRetrievalService now lives in the contract layer to keep
    capability dependencies pointing at contracts (AES201), not peer modules.

Solusi:
    Re-export the contract-layer implementation so existing imports
    (modules.compositor.src.capabilities_layer_service.LayerRetrievalService)
    keep working without a capability->capability dependency.
"""

from modules.shared.src.compositor.contract_layer_service import (
    LayerRetrievalProtocol,
    LayerRetrievalService,
)

__all__ = ["LayerRetrievalProtocol", "LayerRetrievalService"]
