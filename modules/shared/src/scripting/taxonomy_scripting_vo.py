"""Small shared sequencing value used by the legacy compositor surface."""

from enum import StrEnum


class SequencingStrategy(StrEnum):
    """Select how a legacy compositor utility schedules its actions."""

    SEQUENTIAL = "sequential"
    PARALLEL = "parallel"
    STAGGERED = "staggered"


__all__ = ["SequencingStrategy"]
