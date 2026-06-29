"""
Module: shared.system

Tujuan:
    Menyediakan shared types untuk system feature (events, protocols).

Masalah:
    System types perlu diakses oleh module system dan module lain.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder system.
"""

from .taxonomy_system_event import (
    PhaseChangedEvent,
    FrameCompletedEvent,
    ProgressUpdatedEvent,
    ETAUpdatedEvent,
)
from .contract_system_protocol import *

__all__ = [
    "PhaseChangedEvent",
    "FrameCompletedEvent",
    "ProgressUpdatedEvent",
    "ETAUpdatedEvent",
]
