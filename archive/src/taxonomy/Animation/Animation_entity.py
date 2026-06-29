"""Goal: Animator entity — state management only."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional
import random

# Sibling imports (vertical slice - from Animation_vo)
from .Animation_vo import (
    FrameNumber,
    FrameCount,
    AnimationProgress,
    PlaybackState,
    ActorState,
    ToolType,
    CacheConfig,
    PlaybackConfig,
    JitterConfig,
)

# Cross-domain imports (from Camera - will be reorganized later)
from src.domain.Camera.Camera_vo import WorldCoordinate

# ── Virtual Actor ──


@dataclass(frozen=True)
class VirtualActor:
    """Immutable snapshot of a virtual actor's state."""

    position: WorldCoordinate = field(default_factory=WorldCoordinate)
    state: ActorState = ActorState.IDLE
    tool_id: ToolType = ToolType.DEFAULT_CURSOR
    metadata: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        x: float,
        y: float,
        state: ActorState = ActorState.IDLE,
        tool: ToolType = ToolType.DEFAULT_CURSOR,
    ) -> "VirtualActor":
        return cls(position=WorldCoordinate(x=x, y=y), state=state, tool_id=tool)


# ── Playback Controller ──


@dataclass
class PlaybackController:
    """Playback state for animator timeline control."""

    state: PlaybackState = PlaybackState.STOPPED
    current_frame: FrameNumber = field(default_factory=FrameNumber)
    total_frames: FrameCount = field(default_factory=FrameCount)
    loop_count: int = 0
    config: PlaybackConfig = field(default_factory=PlaybackConfig)

    @property
    def progress(self) -> float:
        if self.total_frames.count == 0:
            return 1.0
        return float(min(1.0, self.current_frame.frame / self.total_frames.count))

    @property
    def is_complete(self) -> bool:
        return (
            self.current_frame.frame >= self.total_frames.count
            and self.loop_count >= self.config.max_loops
        )

    def advance(self, frames: int = 1) -> bool:
        if self.state != PlaybackState.PLAYING:
            return False
        new_frame = self.current_frame.frame + frames
        if new_frame >= self.total_frames.count:
            new_frame = 0
            object.__setattr__(self, "loop_count", self.loop_count + 1)
            if self.loop_count >= self.config.max_loops:
                object.__setattr__(self, "state", PlaybackState.STOPPED)
        object.__setattr__(self, "current_frame", FrameNumber(frame=new_frame))
        return True

    def play(self) -> None:
        object.__setattr__(self, "state", PlaybackState.PLAYING)

    def pause(self) -> None:
        object.__setattr__(self, "state", PlaybackState.PAUSED)

    def stop(self) -> None:
        object.__setattr__(self, "state", PlaybackState.STOPPED)
        object.__setattr__(self, "current_frame", FrameNumber(frame=0))


# ── Cache Manager ──


@dataclass
class AnimationCache:
    """Cache for computed animation frames."""

    cached_frames: Dict[int, Any] = field(default_factory=dict)
    config: CacheConfig = field(default_factory=CacheConfig)
    hit_count: int = 0
    miss_count: int = 0

    def get(self, frame: FrameNumber) -> Optional[Any]:
        if frame.frame in self.cached_frames:
            object.__setattr__(self, "hit_count", self.hit_count + 1)
            return self.cached_frames[frame.frame]
        object.__setattr__(self, "miss_count", self.miss_count + 1)
        return None

    def put(self, frame: FrameNumber, data: Any) -> None:
        if len(self.cached_frames) >= self.config.max_entries:
            oldest = next(iter(self.cached_frames))
            del self.cached_frames[oldest]
        self.cached_frames[frame.frame] = data

    @property
    def hit_rate(self) -> float:
        total = self.hit_count + self.miss_count
        if total == 0:
            return 0.0
        return self.hit_count / total


# ── Jitter Engine ──


@dataclass
class JitterEngine:
    """Adds human-like variation to animation for realism."""

    config: JitterConfig = field(default_factory=JitterConfig)

    def apply(self, value: float) -> float:
        if self.config.is_disabled:
            return value
        rng = random.Random(self.config.seed + int(value * self.config.multiplier))
        return value + rng.uniform(-self.config.intensity, self.config.intensity)


__all__ = [
    "VirtualActor",
    "PlaybackController",
    "AnimationCache",
    "JitterEngine",
]
