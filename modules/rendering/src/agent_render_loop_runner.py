"""
Module: render_loop_runner.py

Tujuan:
    Timeline + Compositor → Frame-by-frame render loop execution

Masalah:
    Main render loop must handle cancellation, time limits, memory pressure, and progress reporting

Solusi:
    Runs the core render loop: iterates frames, calls compositor, pipes to encoder, tracks progress
"""

import gc
from collections.abc import Callable
from types import MethodType, SimpleNamespace
from typing import Any

# from src.core._02_capabilities._02_animator import AnimationController
# from src.core._02_capabilities._03_compositor import FrameCompositor
from src.core._02_capabilities._04_rendering._04_pipelines.progress_emitter import (
    ProgressEmitter,
)

# Import from protocol directly (avoid circular import)
from src.core._02_capabilities._04_rendering.rendering_protocol import (
    CameraEntity,
    PipelineConfig,
    PipelineState,
    TimelineEntity,
    VideoPort,
)


def _RenderLoopRunner____init__(
    self,
    config: PipelineConfig,
    video_port: VideoPort,
    camera: CameraEntity,
    emitter: ProgressEmitter,
    get_elapsed: Callable[[float], float],
    check_cancelled: Callable[[], bool],
):
    self.config = config
    self.video_port = video_port
    self.camera = camera
    self.emitter = emitter
    self.get_elapsed = get_elapsed
    self.check_cancelled = check_cancelled


def _RenderLoopRunner__run(
    self,
    timeline: TimelineEntity,
    controller: Any,
    compositor: Any,
    total_frames: int,
    start_time: float,
) -> bool:
    """Run the render loop. Returns True if completed, False if cancelled."""
    for frame_num, timestamp in timeline.iterate_frames(self.config.fps):
        if self.check_cancelled():
            self.video_port.cancel()
            self.emitter.emit(
                PipelineState.CANCELLED, frame_num, total_frames, "Cancelled"
            )
            return False
        controller.reset_frame_state()
        active_actions = timeline.get_actions_at(timestamp)
        for action in active_actions:
            duration = action.end_time - action.start_time
            progress = (
                (timestamp - action.start_time) / duration if duration > 0 else 1.0
            )
            progress = max(0.0, min(1.0, progress))
            controller.update(action, progress)
        camera_action = timeline.get_camera_at(timestamp)
        if camera_action and hasattr(camera_action, "target"):
            self.camera.calculate_pan_to(camera_action.target)
        if camera_action and hasattr(camera_action, "zoom"):
            self.camera.zoom = camera_action.zoom
        frame = compositor.compose_frame(self.camera, controller)
        self.video_port.add_frame(frame)
        elapsed = self.get_elapsed(start_time)
        remaining = elapsed / max(frame_num, 1) * (total_frames - frame_num)
        self.emitter.emit(
            PipelineState.RENDERING,
            frame_num,
            total_frames,
            f"Frame {frame_num}/{total_frames}",
            elapsed,
            remaining,
        )
        if frame_num > 0 and frame_num % self.config.batch_size == 0:
            gc.collect()
    return True


def RenderLoopRunner(*args, **kwargs):
    """Factory compatibility wrapper replacing class `RenderLoopRunner`."""
    _obj = SimpleNamespace(_capability_name="RenderLoopRunner")
    setattr(_obj, "run", MethodType(_RenderLoopRunner__run, _obj))
    _RenderLoopRunner____init__(_obj, *args, **kwargs)
    return _obj
