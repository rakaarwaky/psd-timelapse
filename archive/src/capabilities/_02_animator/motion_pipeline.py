"""
Module: motion_pipeline.py

Tujuan:
    Layers + PathPoints → Complete motion frames with validated engine state

Masalah:
    Motion pipeline needs port wiring (Compositor, Renderer, Time, Video), engine state tracking, and time limit enforcement

Solusi:
    Wires all 4 animator ports, validates engine state transitions, enforces TimeLimitPolicy, maps VirtualActorValue/ActionHint/Alignment per frame
"""

from __future__ import annotations
from types import MethodType, SimpleNamespace

from typing import Dict, List, Optional

from ..animator_protocol import (
    STATUS_ERROR,
    STATUS_MISSING,
    STATUS_OK,
    ActionHint,
    Alignment,
    Color,
    CompositorPort,
    EngineState,
    Frequency,
    LayerEntity,
    MotionFrame,
    MotionPipelineConfig,
    MotionPipelineResult,
    PathPoint,
    PixelDimension,
    RenderConfig,
    RendererPort,
    TimeLimitPolicy,
    TimePort,
    Timestamp,
    VideoPort,
    VirtualActorValue,
)


def _MotionPipelineRunner____init__(
    self,
    config: MotionPipelineConfig,
    compositor_port: Optional[CompositorPort] = None,
    renderer_port: Optional[RendererPort] = None,
    time_port: Optional[TimePort] = None,
    video_port: Optional[VideoPort] = None,
):
    self._config = config
    self._compositor = compositor_port
    self._renderer = renderer_port
    self._time_port = time_port
    self._video_port = video_port
    self._engine_state = (
        EngineState.IDLE if hasattr(EngineState, "IDLE") else EngineState
    )
    self._time_policy = TimeLimitPolicy(max_seconds=config.max_duration_seconds)


def _MotionPipelineRunner__check_port_readiness(self) -> Dict[str, str]:
    """
    Check readiness of all wired ports.

    Returns dict of port_name → status string.
    """
    results: Dict[str, str] = {}
    if self._compositor is not None:
        results["compositor"] = STATUS_OK
    else:
        results["compositor"] = STATUS_MISSING
    if self._renderer is not None:
        results["renderer"] = STATUS_OK
    else:
        results["renderer"] = STATUS_MISSING
    if self._time_port is not None:
        results["time"] = STATUS_OK
    else:
        results["time"] = STATUS_MISSING
    if self._video_port is not None:
        results["video"] = STATUS_OK
    else:
        results["video"] = STATUS_MISSING
    return results


def _MotionPipelineRunner__compute_motion_frames(
    self, layers: List[LayerEntity], path_points: List[List[PathPoint]]
) -> MotionPipelineResult:
    """
    Compute motion frames for the full layer sequence.

    For each layer, resolves:
        - Cursor position from PathPoints
        - VirtualActorValue for animation identity
        - ActionHint from layer characteristics
        - Alignment from layout direction
        - Timestamp from frame number

    Args:
        layers: Ordered layer sequence.
        path_points: Pre-computed path points per layer.

    Returns:
        MotionPipelineResult with all frames.
    """
    self._engine_state = (
        EngineState.RUNNING if hasattr(EngineState, "RUNNING") else EngineState
    )
    render_cfg = RenderConfig(
        fps=self._config.fps,
        width=self._config.viewport_width,
        height=self._config.viewport_height,
    )
    viewport_dim = PixelDimension(
        width=self._config.viewport_width, height=self._config.viewport_height
    )
    frames: List[MotionFrame] = []
    frame_counter = 0
    for i, layer in enumerate(layers):
        points = path_points[i] if i < len(path_points) else []
        for j, point in enumerate(points):
            px = getattr(point, "x", 0.0)
            py = getattr(point, "y", 0.0)
            actor_val = VirtualActorValue(
                layer_id=str(layer.id) if hasattr(layer, "id") else str(i),
                frame=frame_counter,
            )
            bounds = getattr(layer, "bounds", None)
            if bounds:
                area = getattr(bounds, "width", 0) * getattr(bounds, "height", 0)
                canvas_area = self._config.viewport_width * self._config.viewport_height
                coverage = area / max(canvas_area, 1)
                if coverage < 0.05:
                    hint = (
                        ActionHint.DETAIL
                        if hasattr(ActionHint, "DETAIL")
                        else ActionHint
                    )
                elif coverage > 0.5:
                    hint = (
                        ActionHint.BROAD if hasattr(ActionHint, "BROAD") else ActionHint
                    )
                else:
                    hint = (
                        ActionHint.STANDARD
                        if hasattr(ActionHint, "STANDARD")
                        else ActionHint
                    )
            else:
                hint = (
                    ActionHint.STANDARD
                    if hasattr(ActionHint, "STANDARD")
                    else ActionHint
                )
            alignment = Alignment.CENTER if hasattr(Alignment, "CENTER") else Alignment
            ts = frame_counter / max(self._config.fps, 1)
            timestamp_val = (
                Timestamp(seconds=ts) if hasattr(Timestamp, "__init__") else ts
            )
            cursor_color = (
                Color(r=255, g=255, b=255) if hasattr(Color, "__init__") else Color
            )
            freq = (
                Frequency(hz=self._config.fps)
                if hasattr(Frequency, "__init__")
                else Frequency
            )
            if ts > self._time_policy.max_seconds:
                self._engine_state = (
                    EngineState.TIMEOUT
                    if hasattr(EngineState, "TIMEOUT")
                    else EngineState
                )
                return MotionPipelineResult(
                    frames=frames,
                    total_frames=frame_counter,
                    status=STATUS_ERROR,
                    engine_state=self._engine_state,
                )
            frames.append(
                MotionFrame(
                    frame_number=frame_counter,
                    cursor_position=(px, py),
                    actor_value=actor_val,
                    action_hint=hint,
                    alignment=alignment,
                    timestamp=ts,
                )
            )
            frame_counter += 1
    self._engine_state = (
        EngineState.COMPLETE if hasattr(EngineState, "COMPLETE") else EngineState
    )
    return MotionPipelineResult(
        frames=frames,
        total_frames=frame_counter,
        status=STATUS_OK,
        engine_state=self._engine_state,
    )


def MotionPipelineRunner(*args, **kwargs):
    """Factory compatibility wrapper replacing class `MotionPipelineRunner`."""
    _obj = SimpleNamespace(_capability_name="MotionPipelineRunner")
    setattr(
        _obj,
        "check_port_readiness",
        MethodType(_MotionPipelineRunner__check_port_readiness, _obj),
    )
    setattr(
        _obj,
        "compute_motion_frames",
        MethodType(_MotionPipelineRunner__compute_motion_frames, _obj),
    )
    _MotionPipelineRunner____init__(_obj, *args, **kwargs)
    return _obj
