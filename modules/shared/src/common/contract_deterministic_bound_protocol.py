# PURPOSE: Protocol for deterministic bound constraints

from dataclasses import dataclass


@dataclass(frozen=True)
class RenderLoopConfig:
    """Configuration for deterministic render loop."""

    total_frames: int
    frame_rate: float
    timeout_seconds: int = 60
    kill_switch_enabled: bool = True
    deterministic: bool = True


class DeterministicBoundGuard:
    """
    Contract for ensuring deterministic execution within resource bounds.
    """

    def __init__(self, config: RenderLoopConfig):
        self.config = config
