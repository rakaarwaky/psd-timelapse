"""Re-export of VisibilityChecker through the contract layer.

Purpose: Provide a contract-layer import path for VisibilityChecker so that capability files can import it without violating AES201.
"""

from modules.compositor.src.capabilities_coordinate_mapper import (
    VisibilityChecker as VisibilityChecker,
)

__all__ = ["VisibilityChecker"]
