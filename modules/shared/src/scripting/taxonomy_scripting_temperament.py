"""Scripting temperament taxonomy.

Minimal definitions required by the scripting capability layer. The
full temperament model was removed during the AES v2 simplification; these
stubs preserve the constructor signatures observed at the call sites.
"""

from dataclasses import dataclass
from enum import StrEnum


class TemperamentStyle(StrEnum):
    METHODICAL = "methodical"
    ORGANIC = "organic"
    DRAMATIC = "dramatic"
    CHAOTIC = "chaotic"
    LINEAR = "linear"


@dataclass
class AlgorithmicTemperament:
    style: TemperamentStyle = TemperamentStyle.METHODICAL


__all__ = [
    "TemperamentStyle",
    "AlgorithmicTemperament",
]
