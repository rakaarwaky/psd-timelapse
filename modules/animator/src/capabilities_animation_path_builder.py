# ============================================================
# SECTION: capabilities_animation_curve_builder
# ============================================================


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


# ============================================================
# SECTION: capabilities_bezier_curve_generator
# ============================================================

from src.core._02_capabilities._02_animator.animator_protocol import Vector2
from src.core._02_capabilities._02_animator._02_motion.cubic_bezier import cubic_bezier


def generate_bezier_curve(
    p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, segments: int = 100
) -> list[Vector2]:
    """
    Generate curve points from cubic Bezier control points.

    Args:
        p0: Start point
        p1: Control point 1
        p2: Control point 2
        p3: End point
        segments: Number of segments to divide the curve into

    Returns:
        List of Vector2 points along the curve
    """
    points: list[Vector2] = []
    for i in range(segments + 1):
        t = i / segments
        points.append(cubic_bezier(p0, p1, p2, p3, t))
    return points


# ============================================================
# SECTION: capabilities_easing
# ============================================================


from src.core._02_capabilities._02_animator.animator_protocol import (
    CONSTANT_0_5,
)


def ease_in_out(t: float) -> float:
    """Smooth ease-into-out (cubic)."""
    if t < CONSTANT_0_5:
        return 4 * t * t * t
    return 1 - pow(-2 * t + 2, 3) / 2


# ============================================================
# SECTION: capabilities_linear_interpolator
# ============================================================


from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def _lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between two values."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
    """
    Pure Linear Interpolation (Lerp) between start and end.

    Args:
        start: Starting Vector2.
        end: Ending Vector2.
        t: Normalized progress (0.0 to 1.0).

    Returns:
        Interpolated Vector2 position.
    """
    x = _lerp(start.x, end.x, t)
    y = _lerp(start.y, end.y, t)
    return Vector2(x, y)


# ============================================================
# SECTION: capabilities_path_interpolator
# ============================================================


from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Vector2D as Vector2,
)
from src.core._02_capabilities._02_animator._04_logic.interpolate_linear import (
    interpolate_linear,
)


def interpolate_path(path: AnimationPath, progress: float) -> Vector2:
    """
    Interpolate position along the path based on progress (0.0 to 1.0).
    Assumes points are linear segments distributed along the progress.

    Args:
        path: The AnimationPath containing points.
        progress: Normalized time/progress (0.0 - 1.0).

    Returns:
        Vector2 position at the given progress.
    """
    if not path.points:
        return path.start_position

    # Clamp progress
    calc_progress = max(0.0, min(1.0, progress))

    # Edge case: Single point
    if len(path.points) == 1:
        return path.points[0]

    # Map progress to segment index
    # We have N points, so N-1 segments.
    total_segments = len(path.points) - 1
    float_index = calc_progress * total_segments

    index = int(float_index)

    # Handle end of path
    if index >= total_segments:
        return path.points[-1]

    start_point = path.points[index]
    end_point = path.points[index + 1]

    # Local progress within the segment
    segment_progress = float_index - index

    return interpolate_linear(start_point, end_point, segment_progress)


# ============================================================
# SECTION: capabilities_path_direction_normalizer
# ============================================================


from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    PathDirection,
)


def normalize_path_direction(raw: str) -> PathDirection:
    """
    Normalisasi string ke PathDirection enum.
    Mendukung: 'up', 'down', 'left', 'right', 'clockwise', dll.
    Fallback ke RIGHT.
    """
    normalized = raw.strip().lower().replace("-", "_").replace(" ", "_")
    try:
        return PathDirection(normalized)
    except ValueError:
        try:
            return PathDirection[normalized.upper()]
        except KeyError:
            return PathDirection.RIGHT


def get_direction_vector(
    direction: PathDirection,
    magnitude: float = 1.0,
) -> tuple[float, float]:
    """Konversi PathDirection ke displacement vector."""
    return direction.get_vector(magnitude)


def reverse_direction(direction: PathDirection) -> PathDirection:
    """Dapatkan arah sebaliknya."""
    return direction.get_opposite()


__all__ = [
    "normalize_path_direction",
    "get_direction_vector",
    "reverse_direction",
]


# ============================================================
# SECTION: capabilities_motion_generator
# ============================================================


from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    Vector2D as Vector2,
)


def _lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between two values."""
    t = max(0.0, min(1.0, t))
    return a + (b - a) * t


def generate_motion(
    start: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> AnimationPath:
    """
    Generate a strictly linear interpolation path between start and end.
    High resolution (segments) is used for geometric precision.
    """
    points: list[Vector2] = []

    for i in range(segments + 1):
        t = i / segments
        x = _lerp(start.x, end.x, t)
        y = _lerp(start.y, end.y, t)
        points.append(Vector2(x, y))

    return AnimationPath(
        points=points, duration=duration, start_position=start, end_position=end
    )


def generate_quadratic_motion(
    start: Vector2,
    control: Vector2,
    end: Vector2,
    duration: float,
    segments: int = 600,
) -> AnimationPath:
    """
    Generate a quadratic Bezier path between start and end using a control point.
    """
    points: list[Vector2] = []

    for i in range(segments + 1):
        t = i / segments
        inv_t = 1.0 - t

        # B(t) = (1-t)^2 * P0 + 2(1-t)t * P1 + t^2 * P2
        x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
        y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y

        points.append(Vector2(x, y))

    return AnimationPath(
        points=points, duration=duration, start_position=start, end_position=end
    )


# ============================================================
# SECTION: capabilities_angle_normalizer
# ============================================================


from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Angle,
)


def normalize_rotation(degrees: float) -> Angle:
    """
    Normalisasi sudut mentah ke Angle taxonomy yang di-wrap ke 0-360.
    """
    return Angle(degrees=degrees).normalized


def shortest_rotation_delta(from_degrees: float, to_degrees: float) -> float:
    """
    Hitung delta rotasi terpendek antara dua sudut (-180 to 180).
    Berguna untuk interpolasi animasi agar tidak berputar arah jauh.
    """
    source = Angle(degrees=from_degrees)
    target = Angle(degrees=to_degrees)
    return source.distance_to(target)


def angle_from_radians(radians: float) -> Angle:
    """Factory: buat Angle dari radian, normalisasi otomatis."""
    return Angle.from_radians(radians).normalized


__all__ = ["normalize_rotation", "shortest_rotation_delta", "angle_from_radians"]


# ============================================================
# SECTION: capabilities_speed_profile_resolver
# ============================================================


from __future__ import annotations

from src.core._02_capabilities._02_animator.animator_protocol import (
    Speed,
)


def resolve_speed(pixels_per_second: float) -> Speed:
    """Bungkus float mentah menjadi Speed taxonomy."""
    if pixels_per_second < 0:
        pixels_per_second = 0.0
    return Speed(pixels_per_second=pixels_per_second)


def resolve_speed_preset(preset: str) -> Speed:
    """
    Resolve preset string ke Speed taxonomy.
    Mendukung: 'slow', 'normal', 'fast', 'zero'.
    Default: normal.
    """
    presets = {
        "zero": Speed.zero,
        "slow": Speed.slow,
        "normal": Speed.normal,
        "fast": Speed.fast,
    }
    factory = presets.get(preset.strip().lower(), Speed.normal)
    return factory()


def calculate_travel_distance(speed: Speed, duration_seconds: float) -> float:
    """Hitung jarak tempuh dalam pixel berdasarkan speed dan durasi."""
    return speed.distance_in_time(duration_seconds)


__all__ = ["resolve_speed", "resolve_speed_preset", "calculate_travel_distance"]


# ============================================================
# SECTION: capabilities_animation_path_creator
# ============================================================

from typing import Any

from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimationPath,
    Vector2,
)
from src.core._02_capabilities._02_animator._02_motion.generate_drag_path import (
    generate_drag_path,
)


def create_animation_path(  # type: ignore[no-untyped-def]
    target: Vector2,
    viewport_width: int,
    viewport_height: int,
    path_type: str = "bezier",
    **kwargs: Any,
) -> AnimationPath:
    """Factory: Create animation path."""
    if path_type == "linear":
        start = kwargs.get("start_position", Vector2(0, 0))  # Fallback
        return AnimationPath(
            points=[start, target],
            duration=kwargs.get("duration", 1.0),
            start_position=start,
            end_position=target,
        )
    else:
        # Pass viewport dims to generator
        return generate_drag_path(target, viewport_width, viewport_height, **kwargs)
