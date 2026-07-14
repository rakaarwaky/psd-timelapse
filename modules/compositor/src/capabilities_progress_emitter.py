"""
Module: progress_emitter.py

Tujuan:
    Frame count → Progress events for UI/WebSocket

Masalah:
    Client needs real-time progress updates during rendering

Solusi:
    Emits progress events (percentage, ETA, frame count) at configurable intervals
"""

from types import MethodType, SimpleNamespace

from ..contract_rendering_protocol import DomainEvent, NotificationPort
from ..contract_rendering_protocol import (
    PipelineProgress,
    PipelineState,
    ProgressCallback,
)


def _ProgressEmitter____init__(
    self, notifier: NotificationPort, callback: ProgressCallback | None = None
):
    self.notifier = notifier
    self._callback = callback
    self._state = PipelineState.IDLE


def _ProgressEmitter__set_callback(self, callback: ProgressCallback) -> None:
    self._callback = callback


def _ProgressEmitter__current_state(self) -> PipelineState:
    return self._state


def _ProgressEmitter__emit(
    self,
    state: PipelineState,
    current: int,
    total: int,
    message: str,
    elapsed: float = 0,
    remaining: float = 0,
) -> None:
    self._state = state
    progress_data = {
        "state": state.value,
        "current_frame": current,
        "total_frames": total,
        "message": message,
        "elapsed_seconds": elapsed,
        "estimated_remaining": remaining,
        "percent": current / total * 100 if total > 0 else 0,
    }
    self.notifier.publish(DomainEvent.RENDER_PROGRESS, progress_data)
    if self._callback:
        self._callback(
            PipelineProgress(
                state=state,
                current_frame=current,
                total_frames=total,
                current_phase=state.value,
                message=message,
                elapsed_seconds=elapsed,
                estimated_remaining=remaining,
            )
        )


def ProgressEmitter(*args, **kwargs):
    """Factory compatibility wrapper replacing class `ProgressEmitter`."""
    _obj = SimpleNamespace(_capability_name="ProgressEmitter")
    setattr(_obj, "set_callback", MethodType(_ProgressEmitter__set_callback, _obj))
    setattr(_obj, "emit", MethodType(_ProgressEmitter__emit, _obj))
    _ProgressEmitter____init__(_obj, *args, **kwargs)
    setattr(_obj, "current_state", _ProgressEmitter__current_state(_obj))
    return _obj
