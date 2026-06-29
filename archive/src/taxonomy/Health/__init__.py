"""Goal: Health domain exports."""

from __future__ import annotations

from .Health_event import (
    WarningRaisedEvent,
    ErrorOccurredEvent,
    SystemRecoveredEvent,
    MemoryHighEvent,
    DiskSpaceLowEvent,
)

__all__ = [
    "WarningRaisedEvent",
    "ErrorOccurredEvent",
    "SystemRecoveredEvent",
    "MemoryHighEvent",
    "DiskSpaceLowEvent",
]
