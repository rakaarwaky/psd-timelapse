"""
Action Operations Module

Combines: action_type_resolver, temperament_operations

Responsibilities:
- Index + layer kind → Alternating action type
- Temperament string → Profile conversion
"""

from __future__ import annotations

from ..scripting_protocol import BaseTemperamentProfile, RevealStyle


# --- Action Type Resolver ---


def get_alternating_action_type(index: int) -> RevealStyle:
    """
    Get animation type based on index for alternating pattern.

    Pattern: DRAG, BRUSH, DRAG, BRUSH, ...

    Args:
        index: Layer index (0-based).

    Returns:
        RevealStyle.DRAG or RevealStyle.BRUSH
    """
    if index % 2 == 0:
        return RevealStyle.DRAG
    else:
        return RevealStyle.BRUSH


# --- Temperament Operations ---


def get_temperament_from_string(value: str) -> BaseTemperamentProfile:
    """Convert textual temperament label to canonical profile."""
    normalized = value.lower().strip()
    mapping = {
        "aggressive": BaseTemperamentProfile.AGGRESSIVE,
        "calm": BaseTemperamentProfile.CALM,
        "chaotic": BaseTemperamentProfile.CHAOTIC,
        "methodical": BaseTemperamentProfile.METHODICAL,
        "dramatic": BaseTemperamentProfile.DRAMATIC,
        "fast": BaseTemperamentProfile.AGGRESSIVE,
        "slow": BaseTemperamentProfile.CALM,
        "erratic": BaseTemperamentProfile.CHAOTIC,
        "systematic": BaseTemperamentProfile.METHODICAL,
        "cinematic": BaseTemperamentProfile.DRAMATIC,
    }
    return mapping.get(normalized, BaseTemperamentProfile.METHODICAL)


def temperament_to_dict(profile: BaseTemperamentProfile) -> dict[str, str]:
    """Serialize temperament profile."""
    return {"name": profile.value, "desc": profile.describe()}
