# PURPOSE: Narrative temperament configuration

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional
import secrets


_SECURE_RANDOM = secrets.SystemRandom()


# ── Temperament Style ──


class TemperamentStyle(Enum):
    """Algorithmic temperament profiles for human-like animation variation."""

    METHODICAL = "methodical"
    SPONTANEOUS = "spontaneous"
    PRECISE = "precise"
    EXPRESSIVE = "expressive"
    HESITANT = "hesitant"
    CONFIDENT = "confident"

    @property
    def is_fast(self) -> bool:
        return self in (TemperamentStyle.SPONTANEOUS, TemperamentStyle.CONFIDENT)

    @property
    def is_deliberate(self) -> bool:
        return self in (TemperamentStyle.METHODICAL, TemperamentStyle.PRECISE)


# ── Speed Profile ──


@dataclass(frozen=True)
class SpeedProfile:
    """Speed characteristics for a temperament."""

    base_speed: float = 1.0
    variation: float = 0.2
    acceleration: float = 0.5
    deceleration: float = 0.8
    pause_probability: float = 0.05

    def __post_init__(self):
        object.__setattr__(self, "base_speed", max(0.1, self.base_speed))
        object.__setattr__(self, "variation", max(0.0, min(1.0, self.variation)))
        object.__setattr__(
            self, "pause_probability", max(0.0, min(1.0, self.pause_probability))
        )

    def apply_variation(self, base: float) -> float:
        return base * (1.0 + _SECURE_RANDOM.uniform(-self.variation, self.variation))

    def should_pause(self) -> bool:
        return _SECURE_RANDOM.random() < self.pause_probability


# ── Hesitation Profile ──


@dataclass(frozen=True)
class HesitationProfile:
    """Hesitation characteristics — how often and how long an actor hesitates."""

    frequency: float = 0.1
    min_duration_frames: int = 2
    max_duration_frames: int = 15
    recovery_speed: float = 0.8

    def __post_init__(self):
        object.__setattr__(self, "frequency", max(0.0, min(1.0, self.frequency)))

    def should_hesitate(self) -> bool:
        return _SECURE_RANDOM.random() < self.frequency

    def get_hesitation_duration(self) -> int:
        return _SECURE_RANDOM.randint(self.min_duration_frames, self.max_duration_frames)


# ── Variation Profile ──


class VariationMode(Enum):
    """How variation is applied to animation."""

    UNIFORM = "uniform"
    GAUSSIAN = "gaussian"
    PERLIN = "perlin"
    STEP = "step"


@dataclass(frozen=True)
class VariationProfile:
    """Temporal and spatial variation for organic feel."""

    mode: VariationMode = VariationMode.GAUSSIAN
    intensity: float = 0.3
    frequency: float = 0.1
    seed: Optional[int] = None

    def __post_init__(self):
        object.__setattr__(self, "intensity", max(0.0, min(1.0, self.intensity)))

    def get_variance(self) -> float:
        if self.mode == VariationMode.GAUSSIAN:
            return _SECURE_RANDOM.gauss(0, self.intensity)
        return _SECURE_RANDOM.uniform(-self.intensity, self.intensity)


# ── Algorithmic Temperament ──


@dataclass(frozen=True)
class AlgorithmicTemperament:
    """Complete temperament profile combining speed, hesitation, and variation."""

    style: TemperamentStyle = TemperamentStyle.METHODICAL
    speed: SpeedProfile = field(default_factory=SpeedProfile)
    hesitation: HesitationProfile = field(default_factory=HesitationProfile)
    variation: VariationProfile = field(default_factory=VariationProfile)
    speed_multiplier: float = 1.0
    variance_tolerance: float = 0.2

    def __post_init__(self):
        if self.speed_multiplier == 1.0 and self.speed.base_speed != 1.0:
            object.__setattr__(self, "speed_multiplier", self.speed.base_speed)
        if self.variance_tolerance == 0.2 and self.speed.variation != 0.2:
            object.__setattr__(self, "variance_tolerance", self.speed.variation)

    @staticmethod
    def defaults() -> Dict[TemperamentStyle, "AlgorithmicTemperament"]:
        return {
            TemperamentStyle.METHODICAL: AlgorithmicTemperament(
                style=TemperamentStyle.METHODICAL,
                speed=SpeedProfile(
                    base_speed=0.7, variation=0.1, pause_probability=0.08
                ),
                hesitation=HesitationProfile(frequency=0.15),
                variation=VariationProfile(intensity=0.1),
                speed_multiplier=0.7,
                variance_tolerance=0.1,
            ),
            TemperamentStyle.SPONTANEOUS: AlgorithmicTemperament(
                style=TemperamentStyle.SPONTANEOUS,
                speed=SpeedProfile(
                    base_speed=1.4, variation=0.4, pause_probability=0.02
                ),
                hesitation=HesitationProfile(frequency=0.03, max_duration_frames=5),
                variation=VariationProfile(intensity=0.5),
                speed_multiplier=1.4,
                variance_tolerance=0.4,
            ),
            TemperamentStyle.PRECISE: AlgorithmicTemperament(
                style=TemperamentStyle.PRECISE,
                speed=SpeedProfile(base_speed=0.8, variation=0.05, acceleration=0.9),
                hesitation=HesitationProfile(frequency=0.05),
                variation=VariationProfile(mode=VariationMode.STEP, intensity=0.05),
                speed_multiplier=0.8,
                variance_tolerance=0.05,
            ),
            TemperamentStyle.EXPRESSIVE: AlgorithmicTemperament(
                style=TemperamentStyle.EXPRESSIVE,
                speed=SpeedProfile(base_speed=1.1, variation=0.5, acceleration=0.6),
                hesitation=HesitationProfile(frequency=0.1, min_duration_frames=3),
                variation=VariationProfile(mode=VariationMode.PERLIN, intensity=0.4),
                speed_multiplier=1.1,
                variance_tolerance=0.5,
            ),
            TemperamentStyle.HESITANT: AlgorithmicTemperament(
                style=TemperamentStyle.HESITANT,
                speed=SpeedProfile(
                    base_speed=0.5, variation=0.15, pause_probability=0.15
                ),
                hesitation=HesitationProfile(frequency=0.3, max_duration_frames=20),
                variation=VariationProfile(intensity=0.2),
                speed_multiplier=0.5,
                variance_tolerance=0.15,
            ),
            TemperamentStyle.CONFIDENT: AlgorithmicTemperament(
                style=TemperamentStyle.CONFIDENT,
                speed=SpeedProfile(base_speed=1.2, variation=0.15, acceleration=0.8),
                hesitation=HesitationProfile(frequency=0.02),
                variation=VariationProfile(intensity=0.15),
                speed_multiplier=1.2,
                variance_tolerance=0.15,
            ),
        }

    @property
    def estimated_speed_multiplier(self) -> float:
        return self.speed.base_speed * (1.0 - self.hesitation.frequency * 0.5)

    @property
    def is_human_like(self) -> bool:
        return self.speed.variation > 0.1 or self.hesitation.frequency > 0.05


__all__ = [
    "TemperamentStyle",
    "SpeedProfile",
    "HesitationProfile",
    "VariationMode",
    "VariationProfile",
    "AlgorithmicTemperament",
]
