"""Stateless classification helper for timeline planning."""

from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
)

_REVEAL_NONE = "none"


def count_animated(classifications: list[LayerClassificationVO]) -> int:
    """Count layers that reveal (non-'none' style)."""
    return sum(1 for c in classifications if c.reveal_style.value != _REVEAL_NONE)


def any_animated(classifications: list[LayerClassificationVO]) -> bool:
    """Return True when at least one layer reveals."""
    return any(c.reveal_style.value != _REVEAL_NONE for c in classifications)


__all__ = ["any_animated", "count_animated"]
