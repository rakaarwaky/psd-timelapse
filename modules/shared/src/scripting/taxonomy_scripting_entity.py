from dataclasses import dataclass, field

from modules.shared.src.scripting.taxonomy_scripting_constant import DEFAULT_FPS
from modules.shared.src.scripting.taxonomy_scripting_vo import TimelineAction


@dataclass
class TimelineEntity:
    """The central aggregate representing an animated timeline sequence."""

    timeline_id: str = ""
    frame_rate: float = DEFAULT_FPS
    duration: float = 0.0
    actions: list[TimelineAction] = field(default_factory=list)

    @property
    def total_duration(self) -> float:
        """Calculate the complete length based on the action boundaries."""
        if not self.actions:
            return 0.0
        return max((a.start_time + a.duration for a in self.actions), default=0.0)
