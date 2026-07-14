"""
Module: contract_composition_functions.py

Tujuan:
    Contract (port) declaring the shared composition functions used across
    compositor capabilities.

Masalah:
    Capability files need compose_psd_content / compose_from_render_states but
    must not import them from a peer capability module (AES201). The interface
    belongs in the contract layer.

Solusi:
    Declare CompositionFunctionsProtocol (the abstraction capabilities depend
    on) and re-export the canonical functions for call sites. The implementation
    lives in modules.compositor.src.capabilities_psd_content_composer.
"""

from __future__ import annotations

from typing import Any, Callable

from modules.compositor.src.capabilities_frame_composer import (
    compose_from_render_states as compose_from_render_states,
)
from modules.compositor.src.capabilities_psd_content_composer import (
    compose_psd_content as compose_psd_content,
)


class CompositionFunctionsProtocol:
    """Structural interface for the shared composition functions.

    Implemented by capabilities_psd_content_composer via module-level
    functions; declared here so consumers depend on the contract, not the peer.
    """

    compose_psd_content: Callable[..., Any]
    compose_from_render_states: Callable[..., Any]


__all__ = [
    "CompositionFunctionsProtocol",
    "compose_psd_content",
    "compose_from_render_states",
]
