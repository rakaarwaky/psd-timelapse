"""
Tujuan:
    Provide unit tests for Geometry Value Objects using real Taxonomy models.
Masalah:
    Previous tests used mocks, which didn't actually test the domain logic or provide code coverage for the real value objects.
Solusi:
    Implement comprehensive tests for Vector2D, Point2D, Rect2D, Transform2D, Size, and Angle using their real implementations from src/core/_01_taxonomy/_01_value_objects.
"""

import math

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    Angle,
    Point2D,
    Rect2D,
    Size,
    Transform2D,
    Vector2D,
)


class TestVector2D:
    def test_creation(self):
        v = Vector2D(10.0, 20.0)
        assert v.x == 10.0
        assert v.y == 20.0
        assert v.to_dict() == {"x": 10.0, "y": 20.0}

    def test_from_dict(self):
        v = Vector2D.from_dict({"x": 5.0, "y": 7.0})
        assert v.x == 5.0
        assert v.y == 7.0

    def test_math_ops(self):
        v1 = Vector2D(10, 20)
        v2 = Vector2D(5, 5)

        assert v1.add(v2) == Vector2D(15, 25)
        assert v1.subtract(v2) == Vector2D(5, 15)
        assert v1.scale(2) == Vector2D(20, 40)

    def test_properties(self):
        v = Vector2D(3, 4)
        assert v.magnitude == 5.0
        assert v.angle_degrees == pytest.approx(53.13, rel=1e-2)

    def test_normalize(self):
        v = Vector2D(10, 0)
        nv = v.normalize()
        assert nv.x == 1.0
        assert nv.y == 0.0
        assert nv.magnitude == 1.0

        zero = Vector2D(0, 0).normalize()
        assert zero == Vector2D(0, 0)

    def test_rotate(self):
        v = Vector2D(1, 0)
        rv = v.rotate(90)
        assert rv.x == pytest.approx(0)
        assert rv.y == pytest.approx(1)

    def test_lerp(self):
        v1 = Vector2D(0, 0)
        v2 = Vector2D(100, 100)
        assert v1.lerp(v2, 0.5) == Vector2D(50, 50)
        assert v1.lerp(v2, -1) == Vector2D(0, 0)
        assert v1.lerp(v2, 2) == Vector2D(100, 100)


class TestPoint2D:
    def test_creation(self):
        p = Point2D(10, 20)
        assert p.x == 10
        assert p.distance_to(Point2D(13, 24)) == 5.0

    def test_to_vector(self):
        p = Point2D(10, 20)
        v = p.to_vector()
        assert v.x == 10
        assert v.y == 20
        assert isinstance(v, Vector2D)

    def test_offset(self):
        p = Point2D(10, 10)
        p2 = p.offset(5, -2)
        assert p2 == Point2D(15, 8)


class TestRect2D:
    def test_creation(self):
        r = Rect2D(0, 0, 100, 50)
        assert r.left == 0
        assert r.right == 100
        assert r.top == 0
        assert r.bottom == 50
        assert r.area() == 5000

    def test_center(self):
        r = Rect2D(10, 20, 100, 50)
        c = r.center()
        assert c == Vector2D(60, 45)

    def test_contains(self):
        r = Rect2D(0, 0, 100, 100)
        assert r.contains_point(Vector2D(50, 50))
        assert not r.contains_point(Vector2D(150, 50))

        inner = Rect2D(10, 10, 50, 50)
        outer = Rect2D(-10, -10, 200, 200)
        assert r.contains_rect(inner)
        assert not r.contains_rect(outer)

    def test_intersection_union(self):
        r1 = Rect2D(0, 0, 100, 100)
        r2 = Rect2D(50, 50, 100, 100)

        inter = r1.intersection(r2)
        assert inter == Rect2D(50, 50, 50, 50)

        uni = r1.union(r2)
        assert uni == Rect2D(0, 0, 150, 150)

        r3 = Rect2D(200, 200, 10, 10)
        assert r1.intersection(r3) is None

    def test_factories(self):
        r1 = Rect2D.from_bounds(0, 0, 100, 50)
        assert r1 == Rect2D(0, 0, 100, 50)

        r2 = Rect2D.from_center(Vector2D(50, 50), 100, 100)
        assert r2 == Rect2D(0, 0, 100, 100)


class TestTransform2D:
    def test_identity(self):
        t = Transform2D.identity()
        p = Point2D(10, 20)
        assert t.apply(p) == p

    def test_translation(self):
        t = Transform2D(position=Vector2D(100, 200))
        p = Point2D(10, 20)
        assert t.apply(p) == Point2D(110, 220)
        assert t.apply_inverse(Point2D(110, 220)) == p

    def test_scale(self):
        t = Transform2D(position=Vector2D(0, 0), scale=2.0)
        p = Point2D(10, 10)
        assert t.apply(p) == Point2D(20, 20)
        assert t.apply_inverse(Point2D(20, 20)) == p

    def test_rotation(self):
        t = Transform2D(position=Vector2D(0, 0), rotation=90)
        p = Point2D(1, 0)
        res = t.apply(p)
        assert res.x == pytest.approx(0)
        assert res.y == pytest.approx(1)

    def test_anchor(self):
        # Rotate 90 deg around (10, 10)
        t = Transform2D(position=Vector2D(0, 0), rotation=90, anchor=Point2D(10, 10))
        p = Point2D(11, 10)  # 1 unit right of anchor
        res = t.apply(p)
        # Should be 1 unit above anchor: (10, 11)
        assert res.x == pytest.approx(10)
        assert res.y == pytest.approx(11)


class TestSize:
    def test_creation(self):
        s = Size(10.0)
        assert s.pixels == 10.0
        assert s.diameter == 20.0
        assert str(s) == "10.0px"

    def test_validation(self):
        with pytest.raises(ValueError):
            Size(-1)

    def test_scale(self):
        s = Size(10).scale(2.5)
        assert s.pixels == 25.0


class TestAngle:
    def test_creation(self):
        a = Angle(90)
        assert a.degrees == 90
        assert a.radians == pytest.approx(math.pi / 2)

    def test_trig(self):
        a = Angle(90)
        assert a.sin == pytest.approx(1)
        assert a.cos == pytest.approx(0)

    def test_normalization(self):
        assert Angle(370).normalized.degrees == 10
        assert Angle(-10).normalized.degrees == 350
        assert Angle(190).normalized_signed.degrees == -170

    def test_distance(self):
        a1 = Angle(10)
        a2 = Angle(350)
        assert a1.distance_to(a2) == -20  # Shortest path is -20 deg
