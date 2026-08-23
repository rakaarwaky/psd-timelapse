"""Domain entity for the sequential scripting timeline."""

from collections.abc import Iterable

from modules.shared.src.common.taxonomy_common_constant import DEFAULT_FPS
from modules.shared.src.common.taxonomy_common_vo import Duration, FrameRate
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    TimelineAction,
    TimelineActionsVO,
    TimelineIdVO,
)


class TimelineEntity:
    """The central aggregate representing an animated timeline sequence."""

    def __init__(
        self,
        timeline_id: TimelineIdVO | str | None = None,
        frame_rate: FrameRate | float | None = None,
        duration: Duration | float | None = None,
        actions: Iterable[TimelineAction] | TimelineActionsVO | None = None,
    ) -> None:
        if timeline_id is None:
            self._timeline_id = TimelineIdVO()
        elif isinstance(timeline_id, TimelineIdVO):
            self._timeline_id = timeline_id
        else:
            self._timeline_id = TimelineIdVO(timeline_id)

        if frame_rate is None:
            self._frame_rate = FrameRate(fps=DEFAULT_FPS)
        elif isinstance(frame_rate, FrameRate):
            self._frame_rate = frame_rate
        else:
            self._frame_rate = FrameRate(fps=frame_rate)

        if duration is None:
            self._duration = Duration(seconds=0.0)
        elif isinstance(duration, Duration):
            self._duration = duration
        else:
            self._duration = Duration(seconds=duration)

        self._actions = TimelineActionsVO.from_iterable(actions or ())

    @property
    def timeline_id(self) -> str:
        """Return the stable timeline identifier value."""
        return self._timeline_id.value

    @property
    def frame_rate(self) -> float:
        """Return the configured frames per second."""
        return self._frame_rate.fps

    @property
    def duration(self) -> float:
        """Return the configured timeline duration in seconds."""
        return self._duration.seconds

    @property
    def actions(self) -> TimelineActionsVO:
        """Return the ordered timeline action collection."""
        return self._actions

    @property
    def total_duration(self) -> float:
        """Calculate the complete length based on the action boundaries."""
        if not self._actions:
            return 0.0
        return max(
            (
                action.start_time
                + action.duration
                + action.clip_duration
                for action in self._actions
            ),
            default=0.0,
        )
