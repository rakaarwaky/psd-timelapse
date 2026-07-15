"""
Module: contract_composition_functions.py

Purpose: Contract (port) declaring the shared composition functions used across compositor capabilities.
"""

from __future__ import annotations

from typing import Any, Callable

from modules.compositor.src.capabilities_frame_composer import (
    PSDContentComposer as PSDContentComposer,
)


class CompositionFunctionsProtocol:
    """Structural interface for the shared composition functions.

    Implemented by capabilities_frame_composer (PSDContentComposer class);
    declared here so consumers depend on the contract, not the peer.
    """

    compose_psd_content: Callable[..., Any]
    compose_from_render_states: Callable[..., Any]


# Re-export the static methods as module-level functions for backward compatibility
compose_psd_content = PSDContentComposer.compose_psd_content
compose_from_render_states = PSDContentComposer.compose_from_render_states

__all__ = [
    "CompositionFunctionsProtocol",
    "compose_psd_content",
    "compose_from_render_states",
]
