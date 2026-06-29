"""
Module: resolve_legacy_narrative_mode.py

Tujuan:
    Menjaga kompatibilitas input narrative lama agar flow scripting tetap stabil.

Masalah:
    Input mode narasi dari surface/client bisa datang dalam format legacy
    (string alias atau enum lama), yang berisiko memicu fallback tidak terkontrol
    atau error runtime pada perencanaan narrative.

Solusi:
    Resolver capability ini menormalisasi mode narasi legacy ke `SimulationMode`
    canonical sebelum dipakai oleh planning flow.
"""

from __future__ import annotations

import warnings

from ..scripting_protocol import SimulationMode

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        SimulationMode as LegacySimulationMode,
    )


_ALIASES: dict[str, SimulationMode] = {
    "organic": SimulationMode.ORGANIC_SESSION,
    "organic_session": SimulationMode.ORGANIC_SESSION,
    "methodical": SimulationMode.METHODICAL_CONSTRUCTION,
    "methodical_construction": SimulationMode.METHODICAL_CONSTRUCTION,
    "chaotic": SimulationMode.CHAOTIC_EXPLORATION,
    "chaotic_exploration": SimulationMode.CHAOTIC_EXPLORATION,
    "dramatic": SimulationMode.DRAMATIC_REVEAL,
    "dramatic_reveal": SimulationMode.DRAMATIC_REVEAL,
    "linear": SimulationMode.LINEAR_TIMELAPSE,
    "linear_timelapse": SimulationMode.LINEAR_TIMELAPSE,
    "raw": SimulationMode.LINEAR_TIMELAPSE,
}


def resolve_legacy_narrative_mode(value: object) -> SimulationMode:
    """
    Normalize any legacy narrative mode representation into canonical SimulationMode.
    """
    if isinstance(value, SimulationMode):
        return value

    if isinstance(value, LegacySimulationMode):
        return SimulationMode(value.value)

    if isinstance(value, str):
        normalized = value.strip().lower().replace("-", "_").replace(" ", "_")
        alias_hit = _ALIASES.get(normalized)
        if alias_hit is not None:
            return alias_hit
        try:
            return SimulationMode(normalized)
        except ValueError:
            return SimulationMode.METHODICAL_CONSTRUCTION

    return SimulationMode.METHODICAL_CONSTRUCTION


__all__ = ["resolve_legacy_narrative_mode"]
