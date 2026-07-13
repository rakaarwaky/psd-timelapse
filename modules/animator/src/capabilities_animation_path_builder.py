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
# SECTION: capabilities_animation_path_builder
# ============================================================

class AnimationPathBuilder(AnimationPathBuilderProtocol):

    # [Public] Generate animation curves from motion paths
    @staticmethod
    def build_animation_curves(
        motion_paths: List[MotionPath],
        easing: EasingFunction = EasingFunction.EASE_IN_OUT,
        target_fps: int = 24,
        enable_jitter: bool = False,
    ) -> List[AnimationCurve]:
        curves = []
        for path in motion_paths:
            keyframes = AnimationPathBuilder._extract_keyframes(path)
            if not keyframes:
                continue
            curve = AnimationCurve(
                easing_function=easing,
                keyframes=keyframes,
            )
            if enable_jitter and len(keyframes) > 2:
                ...
            curves.append(curve)
        return curves

    # [Public] Calculate motion blur intensity based on speed and frame rate
    @staticmethod
    def calculate_motion_blur_intensity(
        speed: Speed,
        frame_rate: int,
        policy: PolicyCinematicMotionBlur = None,
    ) -> float:
        speed_value = getattr(speed, "pixels_per_second", 0.0)
        base_intensity = min(speed_value / 1000.0, 1.0)
        fps_factor = 1.0 - min(frame_rate / 60.0, 1.0)
        intensity = base_intensity * (0.5 + fps_factor * 0.5)
        if policy is not None:
            max_blur = getattr(policy, "max_intensity", 1.0)
            intensity = min(intensity, max_blur)
        return intensity

    # [Public] Generate curve points from cubic Bezier control points
    @staticmethod
    def generate_bezier_curve(
        p0: Vector2, p1: Vector2, p2: Vector2, p3: Vector2, segments: int = 100
    ) -> list[Vector2]:
        points: list[Vector2] = []
        for i in range(segments + 1):
            t = i / segments
            points.append(cubic_bezier_point(p0, p1, p2, p3, t))
        return points

    # [Public] Pure Linear Interpolation between start and end
    @staticmethod
    def interpolate_linear(start: Vector2, end: Vector2, t: float) -> Vector2:
        t = max(0.0, min(1.0, t))
        x = start.x + (end.x - start.x) * t
        y = start.y + (end.y - start.y) * t
        return Vector2(x, y)

    # [Public] Generate a strictly linear interpolation path between start and end
    @staticmethod
    def generate_motion(
        start: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> AnimationPath:
        points: list[Vector2] = []
        for i in range(segments + 1):
            t = i / segments
            x = start.x + (end.x - start.x) * t
            y = start.y + (end.y - start.y) * t
            points.append(Vector2(x, y))
        return AnimationPath(
            points=points, duration=duration, start_position=start, end_position=end
        )

    # [Helper] Extract keyframe data from a motion path
    @staticmethod
    def _extract_keyframes(path: MotionPath) -> List[Keyframe]:
        keyframes = []
        points = getattr(path, "points", []) or []
        total_points = len(points)
        if total_points == 0:
            return keyframes
        for idx, point in enumerate(points):
            t = idx / max(total_points - 1, 1)
            x = getattr(point, "x", 0.0)
            y = getattr(point, "y", 0.0)
            position = Point2D(x=x, y=y)
            transform = Transform2D(
                position=position,
                anchor=AnchorPoint(x=0.5, y=0.5),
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

    # [Utility] Smooth ease-into-out (cubic)
    @staticmethod
    def ease_in_out(t: float) -> float:
        if t < CONSTANT_0_5:
            return 4 * t * t * t
        return 1 - pow(-2 * t + 2, 3) / 2

    # [Utility] Interpolate position along the path based on progress
    @staticmethod
    def interpolate_path(path: AnimationPath, progress: float) -> Vector2:
        if not path.points:
            return path.start_position
        calc_progress = max(0.0, min(1.0, progress))
        if len(path.points) == 1:
            return path.points[0]
        total_segments = len(path.points) - 1
        float_index = calc_progress * total_segments
        index = int(float_index)
        if index >= total_segments:
            return path.points[-1]
        start_point = path.points[index]
        end_point = path.points[index + 1]
        segment_progress = float_index - index
        return AnimationPathBuilder.interpolate_linear(start_point, end_point, segment_progress)

    # [Utility] Normalisasi string ke PathDirection enum
    @staticmethod
    def normalize_path_direction(raw: str) -> PathDirection:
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
        return direction.get_vector(magnitude)

    # [Utility] Dapatkan arah sebaliknya
    @staticmethod
    def reverse_direction(direction: PathDirection) -> PathDirection:
        return direction.get_opposite()

    # [Utility] Generate a quadratic Bezier path between start and end using a control point
    @staticmethod
    def generate_quadratic_motion(
        start: Vector2,
        control: Vector2,
        end: Vector2,
        duration: float,
        segments: int = 600,
    ) -> AnimationPath:
        points: list[Vector2] = []
        for i in range(segments + 1):
            t = i / segments
            inv_t = 1.0 - t
            x = inv_t * inv_t * start.x + 2 * inv_t * t * control.x + t * t * end.x
            y = inv_t * inv_t * start.y + 2 * inv_t * t * control.y + t * t * end.y
            points.append(Vector2(x, y))
        return AnimationPath(
            points=points, duration=duration, start_position=start, end_position=end
        )

    # [Utility] Normalisasi sudut mentah ke Angle taxonomy
    @staticmethod
    def normalize_rotation(degrees: float) -> Angle:
        return Angle(degrees=degrees).normalized

    # [Utility] Hitung delta rotasi terpendek antara dua sudut
    @staticmethod
    def shortest_rotation_delta(from_degrees: float, to_degrees: float) -> float:
        source = Angle(degrees=from_degrees)
        target = Angle(degrees=to_degrees)
        return source.distance_to(target)

    # [Utility] buat Angle dari radian, normalisasi otomatis
    @staticmethod
    def angle_from_radians(radians: float) -> Angle:
        return Angle.from_radians(radians).normalized

    # [Utility] Bungkus float mentah menjadi Speed taxonomy
    @staticmethod
    def resolve_speed(pixels_per_second: float) -> Speed:
        if pixels_per_second < 0:
            pixels_per_second = 0.0
        return Speed(pixels_per_second=pixels_per_second)

    # [Utility] Resolve preset string ke Speed taxonomy
    @staticmethod
    def resolve_speed_preset(preset: str) -> Speed:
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
        return speed.distance_in_time(duration_seconds)

    # [Public] Create animation path
    @staticmethod
    def create_animation_path(
        target: Vector2,
        viewport_width: int,
        viewport_height: int,
        path_type: str = "bezier",
        **kwargs: object,
    ) -> AnimationPath:
        if path_type == "linear":
            start = kwargs.get("start_position", Vector2(0, 0))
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


build_animation_curves = AnimationPathBuilder.build_animation_curves
calculate_motion_blur_intensity = AnimationPathBuilder.calculate_motion_blur_intensity
generate_bezier_curve = AnimationPathBuilder.generate_bezier_curve
ease_in_out = AnimationPathBuilder.ease_in_out
interpolate_linear = AnimationPathBuilder.interpolate_linear
interpolate_path = AnimationPathBuilder.interpolate_path
normalize_path_direction = AnimationPathBuilder.normalize_path_direction
get_direction_vector = AnimationPathBuilder.get_direction_vector
reverse_direction = AnimationPathBuilder.reverse_direction
generate_motion = AnimationPathBuilder.generate_motion
generate_quadratic_motion = AnimationPathBuilder.generate_quadratic_motion
normalize_rotation = AnimationPathBuilder.normalize_rotation
shortest_rotation_delta = AnimationPathBuilder.shortest_rotation_delta
angle_from_radians = AnimationPathBuilder.angle_from_radians
resolve_speed = AnimationPathBuilder.resolve_speed
resolve_speed_preset = AnimationPathBuilder.resolve_speed_preset
calculate_travel_distance = AnimationPathBuilder.calculate_travel_distance
create_animation_path = AnimationPathBuilder.create_animation_path
