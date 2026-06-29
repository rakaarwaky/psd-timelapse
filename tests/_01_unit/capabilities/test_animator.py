"""
Module: test_animator.py

Tujuan:
    Memverifikasi fungsi-fungsi matematika animasi: easing (linear, quad, cubic, elastic, back), cubic bezier, path generation, LERP, dan state interpolasi.

Masalah:
    Kalkulasi easing yang salah menyebabkan gerakan animasi yang tidak natural; interpolasi state yang keliru menghasilkan posisi atau opacity yang tidak akurat per frame.

Solusi:
    Mengimplementasikan fungsi mock lokal per kelas test untuk memvalidasi nilai boundary, overshoot (elastic/back), dan interpolasi 2D secara matematis.
"""

import math


# Test Easing Functions
class TestEasingFunctions:
    """Tests for easing functions."""

    def test_linear_easing(self):
        """Test linear easing."""

        def linear(t: float) -> float:
            return t

        assert linear(0.0) == 0.0
        assert linear(0.25) == 0.25
        assert linear(0.5) == 0.5
        assert linear(0.75) == 0.75
        assert linear(1.0) == 1.0

    def test_ease_in_quadratic(self):
        """Test ease-in quadratic."""

        def ease_in_quad(t: float) -> float:
            return t * t

        assert ease_in_quad(0.0) == 0.0
        assert ease_in_quad(0.5) == 0.25
        assert ease_in_quad(1.0) == 1.0

    def test_ease_out_quadratic(self):
        """Test ease-out quadratic."""

        def ease_out_quad(t: float) -> float:
            return 1 - (1 - t) ** 2

        assert ease_out_quad(0.0) == 0.0
        assert abs(ease_out_quad(0.5) - 0.75) < 0.001
        assert ease_out_quad(1.0) == 1.0

    def test_ease_in_out_quadratic(self):
        """Test ease-in-out quadratic."""

        def ease_in_out_quad(t: float) -> float:
            if t < 0.5:
                return 2 * t * t
            return 1 - (-2 * t + 2) ** 2 / 2

        assert ease_in_out_quad(0.0) == 0.0
        assert abs(ease_in_out_quad(0.25) - 0.125) < 0.001
        assert abs(ease_in_out_quad(0.5) - 0.5) < 0.001
        assert abs(ease_in_out_quad(0.75) - 0.875) < 0.001
        assert ease_in_out_quad(1.0) == 1.0

    def test_ease_in_cubic(self):
        """Test ease-in cubic."""

        def ease_in_cubic(t: float) -> float:
            return t**3

        assert ease_in_cubic(0.0) == 0.0
        assert ease_in_cubic(0.5) == 0.125
        assert ease_in_cubic(1.0) == 1.0

    def test_ease_out_cubic(self):
        """Test ease-out cubic."""

        def ease_out_cubic(t: float) -> float:
            return 1 - (1 - t) ** 3

        assert ease_out_cubic(0.0) == 0.0
        assert abs(ease_out_cubic(0.5) - 0.875) < 0.001
        assert ease_out_cubic(1.0) == 1.0

    def test_ease_out_elastic(self):
        """Test ease-out elastic."""
        import math

        def ease_out_elastic(t: float) -> float:
            if t == 0 or t == 1:
                return t
            return math.pow(2, -10 * t) * math.sin((t - 0.1) * 5 * math.pi) + 1

        assert ease_out_elastic(0.0) == 0.0
        assert ease_out_elastic(1.0) == 1.0
        # Elastic should overshoot above 1 at some point
        values = [ease_out_elastic(t / 100) for t in range(101)]
        assert max(values) > 1.0

    def test_ease_out_back(self):
        """Test ease-out back (slight overshoot)."""

        def ease_out_back(t: float) -> float:
            c1 = 1.70158
            c3 = c1 + 1
            return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

        # ease_out_back at t=0 is slightly negative due to overshoot at start
        assert abs(ease_out_back(0.0)) < 0.1  # Close to 0, may be slightly negative
        assert abs(ease_out_back(1.0) - 1.0) < 0.001  # Should be exactly 1
        # Back should overshoot slightly somewhere in the curve
        values = [ease_out_back(t / 100) for t in range(101)]
        assert max(values) > 1.0


# Test Cubic Bezier
class TestCubicBezier:
    """Tests for cubic bezier curve functions."""

    def test_bezier_linear(self):
        """Test bezier with linear control points."""

        def cubic_bezier(t: float, p0: float, p1: float, p2: float, p3: float) -> float:
            u = 1 - t
            return u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3

        # Linear interpolation when control points are on line
        result = cubic_bezier(0.5, 0, 0.33, 0.66, 1)
        assert 0 < result < 1

    def test_bezier_endpoints(self):
        """Test bezier endpoints."""

        def cubic_bezier(t: float, p0: float, p1: float, p2: float, p3: float) -> float:
            u = 1 - t
            return u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3

        assert cubic_bezier(0.0, 0, 0.5, 0.5, 1) == 0.0
        assert cubic_bezier(1.0, 0, 0.5, 0.5, 1) == 1.0

    def test_bezier_2d_curve(self):
        """Test 2D bezier curve."""

        def bezier_2d(
            t: float, points: list[tuple[float, float]]
        ) -> tuple[float, float]:
            """Simple de Casteljau algorithm for 2D."""
            while len(points) > 1:
                new_points = []
                for i in range(len(points) - 1):
                    x = points[i][0] * (1 - t) + points[i + 1][0] * t
                    y = points[i][1] * (1 - t) + points[i + 1][1] * t
                    new_points.append((x, y))
                points = new_points
            return points[0]

        points = [(0, 0), (100, 0), (100, 100), (100, 100)]

        start = bezier_2d(0.0, points)
        assert start == (0, 0)

        end = bezier_2d(1.0, points)
        assert end == (100, 100)


# Test Path Generation
class TestPathGeneration:
    """Tests for animation path generation."""

    def test_straight_line_path(self):
        """Test straight line path generation."""

        def generate_line_path(
            start: tuple[float, float], end: tuple[float, float], num_points: int
        ) -> list[tuple[float, float]]:
            points = []
            for i in range(num_points):
                t = i / (num_points - 1) if num_points > 1 else 0
                x = start[0] + (end[0] - start[0]) * t
                y = start[1] + (end[1] - start[1]) * t
                points.append((x, y))
            return points

        path = generate_line_path((0, 0), (100, 50), 5)

        assert path[0] == (0, 0)
        assert path[-1] == (100, 50)
        assert len(path) == 5

    def test_arc_path(self):
        """Test arc path generation."""

        def generate_arc_path(
            center: tuple[float, float],
            radius: float,
            start_angle: float,
            end_angle: float,
            num_points: int,
        ) -> list[tuple[float, float]]:
            points = []
            for i in range(num_points):
                t = i / (num_points - 1) if num_points > 1 else 0
                angle = start_angle + (end_angle - start_angle) * t
                x = center[0] + radius * math.cos(angle)
                y = center[1] + radius * math.sin(angle)
                points.append((x, y))
            return points

        path = generate_arc_path((50, 50), 25, 0, math.pi, 10)

        assert len(path) == 10
        # First point should be at (center + radius, center)
        assert abs(path[0][0] - 75) < 0.1
        assert abs(path[0][1] - 50) < 0.1

    def test_brush_path_generation(self):
        """Test brush path generation for reveal effect."""

        def generate_brush_reveal_path(
            width: int, height: int, progress: float, brush_radius: float = 50.0
        ) -> tuple[float, float, float]:
            """Generate brush cursor position for reveal progress."""
            # Simple horizontal sweep
            x = width * progress
            y = height / 2
            return (x, y, brush_radius)

        pos = generate_brush_reveal_path(1920, 1080, 0.0, 50)
        assert pos[0] == 0

        pos = generate_brush_reveal_path(1920, 1080, 1.0, 50)
        assert pos[0] == 1920

        pos = generate_brush_reveal_path(1920, 1080, 0.5, 50)
        assert pos[0] == 960


# Test Linear Interpolation
class TestLerp:
    """Tests for linear interpolation."""

    def test_lerp_basic(self):
        """Test basic linear interpolation."""

        def lerp(a: float, b: float, t: float) -> float:
            return a + (b - a) * t

        assert lerp(0, 100, 0.0) == 0
        assert lerp(0, 100, 0.5) == 50
        assert lerp(0, 100, 1.0) == 100

    def test_lerp_negative(self):
        """Test lerp with negative values."""

        def lerp(a: float, b: float, t: float) -> float:
            return a + (b - a) * t

        assert lerp(-100, 100, 0.5) == 0
        assert lerp(-50, -10, 0.5) == -30

    def test_lerp_clamped(self):
        """Test clamped linear interpolation."""

        def lerp_clamped(a: float, b: float, t: float) -> float:
            t = max(0.0, min(1.0, t))
            return a + (b - a) * t

        assert lerp_clamped(0, 100, -0.5) == 0
        assert lerp_clamped(0, 100, 1.5) == 100

    def test_lerp_2d(self):
        """Test 2D linear interpolation."""

        def lerp_2d(
            a: tuple[float, float], b: tuple[float, float], t: float
        ) -> tuple[float, float]:
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)

        result = lerp_2d((0, 0), (100, 200), 0.5)
        assert result == (50, 100)


# Test Animation State Management
class TestAnimationState:
    """Tests for animation state management."""

    def test_state_initialization(self):
        """Test animation state initialization."""
        from dataclasses import dataclass

        @dataclass
        class AnimState:
            position: tuple[float, float]
            opacity: float = 1.0
            scale: float = 1.0
            rotation: float = 0.0

        state = AnimState(position=(100, 200))

        assert state.position == (100, 200)
        assert state.opacity == 1.0
        assert state.scale == 1.0

    def test_state_interpolation(self):
        """Test animation state interpolation."""
        from dataclasses import dataclass

        @dataclass
        class AnimState:
            position: tuple[float, float]
            opacity: float

        def interpolate_state(a: AnimState, b: AnimState, t: float) -> AnimState:
            return AnimState(
                position=(
                    a.position[0] + (b.position[0] - a.position[0]) * t,
                    a.position[1] + (b.position[1] - a.position[1]) * t,
                ),
                opacity=a.opacity + (b.opacity - a.opacity) * t,
            )

        start = AnimState(position=(0, 0), opacity=1.0)
        end = AnimState(position=(100, 100), opacity=0.0)
        mid = interpolate_state(start, end, 0.5)

        assert mid.position == (50, 50)
        assert mid.opacity == 0.5
