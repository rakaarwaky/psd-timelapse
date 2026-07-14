"""
Module: capabilities_safe_paste.py

Tujuan:
    Facade re-export of SafePasteWorker from the contract layer.

Masalah:
    The canonical SafePasteWorker now lives in the contract layer to keep
    capability dependencies pointing at contracts (AES201), not peer modules.

Solusi:
    Re-export the contract-layer implementation so existing imports
    (modules.compositor.src.capabilities_safe_paste.SafePasteWorker) keep
    working without a capability->capability dependency.
"""

from modules.shared.src.compositor.contract_safe_paste import (
    SafePasteProtocol,
    SafePasteWorker,
)

__all__ = ["SafePasteProtocol", "SafePasteWorker"]
