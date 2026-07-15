"""Re-export of VisibilityChecker through the contract layer.

Tujuan:
    Provide a contract-layer import path for VisibilityChecker so that
    capability files can import it without violating AES201.

Masalah:
    Capability files need VisibilityChecker but cannot import from
    another capability module.

Solusi:
    This contract-layer module re-exports the class, breaking the
    capability-to-capability dependency chain.
"""

from modules.compositor.src.capabilities_coordinate_mapper import (
    VisibilityChecker as VisibilityChecker,
)

__all__ = ["VisibilityChecker"]
