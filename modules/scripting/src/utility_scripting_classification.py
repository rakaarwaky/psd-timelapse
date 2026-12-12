"""Stateless classification helper for timeline planning."""

from modules.scripting.src.taxonomy_scripting_vo import (
    LayerClassificationVO,
    RevealStyleVO,
)


def count_animated(classifications: list[LayerClassificationVO]) -> int:
    """Count layers that reveal (non-'none' style)."""
    return sum(
        1 for c in classifications if c.reveal_style is not RevealStyleVO.NONE
    )


def any_animated(classifications: list[LayerClassificationVO]) -> bool:
    """Return True when at least one layer reveals."""
    return any(c.reveal_style is not RevealStyleVO.NONE for c in classifications)


__all__ = ["any_animated", "count_animated"]
