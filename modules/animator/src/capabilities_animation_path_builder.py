"""Module: capabilities_animation_path_builder.py"""
from typing import List

from modules.shared.src.animator.taxonomy_animator_domain_vo import (
    AnchorPoint,
    AnimationCurve,
    CONSTANT_0_5,
    MotionPath,
    PolicyCinematicMotionBlur,
    Scale2D,
    TemporalState,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    EasingFunction,
    Speed,
)
from modules.shared.src.common.taxonomy_common_vo import (
    Angle,
    AnimationPath,
    Duration,
    Keyframe,
    Transform2D,
    Vector2,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Point2D
from modules.shared.src.animator.taxonomy_animator_bezier_math import cubic_bezier_point
from modules.shared.src.animator.contract_animation_path_builder_protocol import (
    AnimationPathBuilderProtocol,
)

# ============================================================
# SECTION: capabilities_animation_curve_builder
# ============================================================

class AnimationCurveBuilder(AnimationPathBuilderProtocol):
    # [Public] Generate animation curves from motion paths
    @staticmethod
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
        for path in motion_paths:
            keyframes = AnimationCurveBuilder._extract_keyframes(path)
            if not keyframes:
                continue

            # Build the curve
            curve = AnimationCurve(
                easing_function=easing,
                keyframes=keyframes,
            )
            # Apply micro-jitter for organic feel (if enabled)
            if enable_jitter and len(keyframes) > 2:
                ...
            curves.append(curve)
        return curves

    # [Helper] Extract keyframe data from a motion path
    @staticmethod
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

    # [Helper] Compute the temporal state of an animation from its keyframes
    @staticmethod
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

    # [Utility] Calculate motion blur intensity based on speed and frame rate
    @staticmethod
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

class BezierCurveGenerator:
    # [Utility] Generate curve points from cubic Bezier control points
    @staticmethod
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
            points.append(cubic_bezier_point(p0, p1, p2, p3, t))
        return points

# ============================================================
# SECTION: capabilities_easing
# ============================================================

class EasingCalculator:
    # [Utility] Smooth ease-into-out (cubic)
    @staticmethod
    def ease_in_out(t: float) -> float:
        """Smooth ease-into-out (cubic)."""
        if t < CONSTANT_0_5:
            return 4 * t * t * t
        return 1 - pow(-2 * t + 2, 3) / 2

# ============================================================
# SECTION: capabilities_linear_interpolator
# ============================================================

class LinearInterpolator:
    # [Helper] Linear interpolation between two values
    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        """Linear interpolation between two values."""
        t = max(0.0, min(1.0, t))
        return a + (b - a) * t

    # [Utility] Pure Linear Interpolation (Lerp) between start and end
    @staticmethod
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
        x = LinearInterpolator._lerp(start.x, end.x, t)
        y = LinearInterpolator._lerp(start.y, end.y, t)
        return Vector2(x, y)

# ============================================================
# SECTION: capabilities_path_interpolator
# ============================================================

class PathInterpolator:
    # [Utility] Interpolate position along the path based on progress
    @staticmethod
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
        return LinearInterpolator.interpolate_linear(start_point, end_point, segment_progress)

# ============================================================
# SECTION: capabilities_path_direction_normalizer
# ============================================================

class PathDirectionNormalizer:
    # [Utility] Normalisasi string ke PathDirection enum
    @staticmethod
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

    # [Utility] Konversi PathDirection ke displacement vector
    @staticmethod
    def get_direction_vector(
        direction: PathDirection,
        magnitude: float = 1.0,
    ) -> tuple[float, float]:
        """Konversi PathDirection ke displacement vector."""
        return direction.get_vector(magnitude)

    # [Utility] Dapatkan arah sebaliknya
    @staticmethod
    def reverse_direction(direction: PathDirection) -> PathDirection:
        """Dapatkan arah sebaliknya."""
        return direction.get_opposite()

# ============================================================
# SECTION: capabilities_motion_generator
# ============================================================

class MotionGenerator:
    # [Helper] Linear interpolation between two values
    @staticmethod
    def _lerp(a: float, b: float, t: float) -> float:
        """Linear interpolation between two values."""
        t = max(0.0, min(1.0, t))
        return a + (b - a) * t

    # [Utility] Generate a strictly linear interpolation path between start and end
    @staticmethod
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
            x = MotionGenerator._lerp(start.x, end.x, t)
            y = MotionGenerator._lerp(start.y, end.y, t)
            points.append(Vector2(x, y))
        return AnimationPath(
            points=points, duration=duration, start_position=start, end_position=end
        )

    # [Utility] Generate a quadratic Bezier path between start and end using a control point
    @staticmethod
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

class AngleNormalizer:
    # [Utility] Normalisasi sudut mentah ke Angle taxonomy yang di-wrap ke 0-360
    @staticmethod
    def normalize_rotation(degrees: float) -> Angle:
        """
        Normalisasi sudut mentah ke Angle taxonomy yang di-wrap ke 0-360.
        """
        return Angle(degrees=degrees).normalized

    # [Utility] Hitung delta rotasi terpendek antara dua sudut (-180 to 180)
    @staticmethod
    def shortest_rotation_delta(from_degrees: float, to_degrees: float) -> float:
        """
        Hitung delta rotasi terpendek antara dua sudut (-180 to 180).
        Berguna untuk interpolasi animasi agar tidak berputar arah jauh.
        """
        source = Angle(degrees=from_degrees)
        target = Angle(degrees=to_degrees)
        return source.distance_to(target)

    # [Utility] buat Angle dari radian, normalisasi otomatis
    @staticmethod
    def angle_from_radians(radians: float) -> Angle:
        """Factory: buat Angle dari radian, normalisasi otomatis."""
        return Angle.from_radians(radians).normalized

# ============================================================
# SECTION: capabilities_speed_profile_resolver
# ============================================================

class SpeedProfileResolver:
    # [Utility] Bungkus float mentah menjadi Speed taxonomy
    @staticmethod
    def resolve_speed(pixels_per_second: float) -> Speed:
        """Bungkus float mentah menjadi Speed taxonomy."""
        if pixels_per_second < 0:
            pixels_per_second = 0.0
        return Speed(pixels_per_second=pixels_per_second)

    # [Utility] Resolve preset string ke Speed taxonomy
    @staticmethod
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

    # [Utility] Hitung jarak tempuh dalam pixel berdasarkan speed dan durasi
    @staticmethod
    def calculate_travel_distance(speed: Speed, duration_seconds: float) -> float:
        """Hitung jarak tempuh dalam pixel berdasarkan speed dan durasi."""
        return speed.distance_in_time(duration_seconds)

# ============================================================
# SECTION: capabilities_animation_path_creator
# ============================================================

class AnimationPathCreator:
    # [Public] Create animation path
    @staticmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: int,
        viewport_height: int,
        path_type: str = "bezier",
        **kwargs: object,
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
            margin = 80
            start = kwargs.get("start_position", Vector2(-margin, target.y))
            mid_x = (start.x + target.x) / 2
            mid_y = (start.y + target.y) / 2 - 100
            control = Vector2(mid_x, mid_y)
            duration = kwargs.get("duration", 0.8)
            segments = 100
            points: list[Vector2] = []
            for i in range(segments + 1):
                t = i / segments
                inv_t = 1.0 - t
                x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * target.x
                y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * target.y
                points.append(Vector2(x, y))
            return AnimationPath(
                points=points, duration=duration, start_position=start, end_position=target
            )


build_animation_curves = AnimationCurveBuilder.build_animation_curves
calculate_motion_blur_intensity = AnimationCurveBuilder.calculate_motion_blur_intensity
generate_bezier_curve = BezierCurveGenerator.generate_bezier_curve
ease_in_out = EasingCalculator.ease_in_out
interpolate_linear = LinearInterpolator.interpolate_linear
interpolate_path = PathInterpolator.interpolate_path
normalize_path_direction = PathDirectionNormalizer.normalize_path_direction
generate_motion = MotionGenerator.generate_motion
generate_quadratic_motion = MotionGenerator.generate_quadratic_motion
shortest_rotation_delta = AngleNormalizer.shortest_rotation_delta
resolve_speed = SpeedProfileResolver.resolve_speed
resolve_speed_preset = SpeedProfileResolver.resolve_speed_preset
calculate_travel_distance = SpeedProfileResolver.calculate_travel_distance
create_animation_path = AnimationPathCreator.create_animation_path

