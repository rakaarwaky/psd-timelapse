"""
Module: build_animation_curves.py

Tujuan:
    Action sequence → AnimationCurve per layer with keyframes

Masalah:
    Multiple animation properties (opacity, position, scale) need synchronized curves

Solusi:
    Builds multi-property AnimationCurves with per-segment easing control from Action definitions
"""

from __future__ import annotations

from typing import List

from ..animator_protocol import (
    AnchorPoint,
    Angle,
    # Animation primitives
    AnimationCurve,
    BaseFlowType,
    BaseFrameRate,
    Duration,
    EasingFunction,
    Keyframe,
    MotionPath,
    Point2D,
    # Misc
    PolicyCinematicMotionBlur,
    Scale2D,
    # Timing
    SequencingStrategy,
    Speed,
    TemporalState,
    # Geometry
    Transform2D,
    # Config
    apply_micro_jitter,
    describe_jitter,
)


def build_animation_curves(
    motion_paths: List[MotionPath],
    easing: EasingFunction = EasingFunction.EASE_IN_OUT,
    target_fps: int = 24,
    enable_jitter: bool = False,
) -> List[AnimationCurve]:
    """
    Generate animation curves from motion paths.

    Each MotionPath describes the trajectory of a layer. This function
    converts each path into an AnimationCurve with proper keyframe
    interpolation and easing.

    Args:
        motion_paths: List of motion paths to convert.
        easing: Default easing function for curves.
        target_fps: Frame rate for temporal calculations.
        enable_jitter: Whether to apply micro-jitter for organic feel.

    Returns:
        List of AnimationCurve objects ready for the timeline.
    """
    curves = []

    frame_rate = BaseFrameRate()
    flow_type = BaseFlowType.LINEAR
    sequencing = SequencingStrategy.CONSECUTIVE

    for path in motion_paths:
        keyframes = _extract_keyframes(path)

        if not keyframes:
            continue

        # Calculate temporal state for this curve
        temporal = _compute_temporal_state(
            keyframes=keyframes,
            fps=target_fps,
        )

        # Build the curve
        curve = AnimationCurve(
            easing_function=easing,
            keyframes=keyframes,
        )

        # Apply micro-jitter for organic feel (if enabled)
        if enable_jitter and len(keyframes) > 2:
            jitter_desc = describe_jitter()
            apply_micro_jitter(keyframes)

        curves.append(curve)

    return curves


def _extract_keyframes(path: MotionPath) -> List[Keyframe]:
    """
    Extract keyframe data from a motion path.

    Converts path control points into discrete Keyframe objects
    with proper timing and transforms.
    """
    keyframes = []

    # Get path points
    points = getattr(path, "points", []) or []
    total_points = len(points)

    if total_points == 0:
        return keyframes

    for idx, point in enumerate(points):
        # Calculate normalized time (0.0 to 1.0)
        t = idx / max(total_points - 1, 1)

        # Extract position from point
        x = getattr(point, "x", 0.0)
        y = getattr(point, "y", 0.0)

        position = Point2D(x=x, y=y)

        # Create transform at this keyframe
        transform = Transform2D(
            position=position,
            anchor=AnchorPoint(x=0.5, y=0.5),  # Center anchor
            scale=Scale2D(x=1.0, y=1.0),
            rotation=Angle(degrees=0.0),
        )

        keyframe = Keyframe(
            time=t,
            value=transform,
        )

        keyframes.append(keyframe)

    return keyframes


def _compute_temporal_state(
    keyframes: List[Keyframe],
    fps: int,
) -> TemporalState:
    """
    Compute the temporal state of an animation from its keyframes.

    Returns a TemporalState describing the animation's current
    temporal position and properties.
    """
    if not keyframes:
        return TemporalState(
            current_time=0.0,
            total_duration=0.0,
            is_playing=False,
        )

    first_time = getattr(keyframes[0], "time", 0.0)
    last_time = getattr(keyframes[-1], "time", 1.0)

    duration_seconds = (last_time - first_time) * (len(keyframes) / fps)
    duration = Duration(seconds=max(duration_seconds, 0.1))

    return TemporalState(
        current_time=first_time,
        total_duration=duration.seconds,
        is_playing=True,
    )


def calculate_motion_blur_intensity(
    speed: Speed,
    frame_rate: int,
    policy: PolicyCinematicMotionBlur = None,
) -> float:
    """
    Calculate motion blur intensity based on speed and frame rate.

    Higher speed + lower frame rate = more blur.
    This uses the cinematic motion blur policy if provided.
    """
    speed_value = getattr(speed, "pixels_per_second", 0.0)

    # Base intensity from speed
    base_intensity = min(speed_value / 1000.0, 1.0)

    # Frame rate factor (lower fps = more blur)
    fps_factor = 1.0 - min(frame_rate / 60.0, 1.0)

    intensity = base_intensity * (0.5 + fps_factor * 0.5)

    # Apply policy limits if available
    if policy is not None:
        max_blur = getattr(policy, "max_intensity", 1.0)
        intensity = min(intensity, max_blur)

    return intensity
