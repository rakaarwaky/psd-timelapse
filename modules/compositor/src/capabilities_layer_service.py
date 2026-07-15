"""
Module: capabilities_layer_service.py

Purpose: Facade re-export of LayerRetrievalService from the contract layer.
"""

from modules.shared.src.compositor.contract_layer_service import (
    LayerRetrievalProtocol,
    LayerRetrievalService,
)

__all__ = ["LayerRetrievalProtocol", "LayerRetrievalService"]
