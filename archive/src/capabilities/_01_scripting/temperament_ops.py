"""
Tujuan: Menyediakan mapper temperament untuk capability scripting.
Masalah: Konversi temperament string/dict sebelumnya berada di taxonomy sebagai helper runtime.
Solusi: Memindahkan mapper temperament ke capability scripting agar transformasi operasional tidak hidup di taxonomy.
"""

from __future__ import annotations

from src.core._01_taxonomy._01_value_objects._08_mechanics.temperament_types import (
    BaseTemperamentProfile,
    TemperamentProfile,
)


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


def temperament_to_dict(profile: TemperamentProfile) -> dict[str, str]:
    """Serialize temperament profile."""
    return {"name": profile.value, "desc": profile.describe()}


__all__ = ["get_temperament_from_string", "temperament_to_dict"]
