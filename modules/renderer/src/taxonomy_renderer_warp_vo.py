"""Stateless perspective-warp math shared by both raster backends.

``find_perspective_coeffs`` solves the eight coefficients that map a source
point pair onto a destination quad; ``_cached_perspective_coeffs`` memoizes
it; ``_layer_bounding_box`` clips projected corners to the canvas; and
``_project_layer_corners`` projects a layer's unit-quad corners through an
MVP matrix into screen points plus their on-canvas bounding box.

The home is taxonomy (not utility) for the same AES201 reason as the other
stateless GL helpers: a utility may not import a sibling utility, so the
shared warp math that the CPU software rasterizer *and* the GPU rasterizer's
CPU-composite path both call has no legal utility home. Both backends import
it; the formula bodies are the single source of truth.
"""

from __future__ import annotations

import functools

import numpy as np

from modules.renderer.src.taxonomy_renderer_constant import (
    PERSPECTIVE_COEFF_CACHE_LIMIT,
)


class RendererWarpHelper:
    """Namespace class for the shared perspective-warp math."""

    @staticmethod
    def find_perspective_coeffs(
        src_points: list[tuple[float, float]],
        dst_points: list[tuple[float, float]],
    ) -> tuple[float, ...]:
        """Solve the eight coefficients mapping src points onto dst points."""
        matrix = []
        for (src_x, src_y), (dst_x, dst_y) in zip(
            src_points, dst_points, strict=False
        ):
            matrix.append(
                [dst_x, dst_y, 1, 0, 0, 0, -src_x * dst_x, -src_x * dst_y]
            )
            matrix.append(
                [0, 0, 0, dst_x, dst_y, 1, -src_y * dst_x, -src_y * dst_y]
            )
        a_mat = np.array(matrix, dtype=np.float64)
        b_vec = np.array(
            [coord for pt in src_points for coord in pt], dtype=np.float64
        )
        res = np.linalg.lstsq(a_mat, b_vec, rcond=None)[0]
        return tuple(float(x) for x in res)

    @staticmethod
    @functools.lru_cache(maxsize=PERSPECTIVE_COEFF_CACHE_LIMIT)
    def _cached_perspective_coeffs(
        src_points: tuple[tuple[float, float], ...],
        dst_points: tuple[tuple[float, float], ...],
    ) -> tuple[float, ...]:
        """Return the perspective coefficients for one point pair, memoized.

        Only successful solves are cached: ``find_perspective_coeffs`` raises
        ``LinAlgError`` on a degenerate quad, and the exception propagates to
        the caller exactly as it does without the cache.
        """
        return RendererWarpHelper.find_perspective_coeffs(
            list(src_points), list(dst_points)
        )

    @staticmethod
    def _layer_bounding_box(
        dst_points: list[tuple[float, float]],
        width: int,
        height: int,
    ) -> tuple[int, int, int, int] | None:
        """Clip projected corners to the canvas, or None when fully outside."""
        xs = [p[0] for p in dst_points]
        ys = [p[1] for p in dst_points]
        min_x = max(0, int(np.floor(min(xs))))
        min_y = max(0, int(np.floor(min(ys))))
        max_x = min(width, int(np.ceil(max(xs))))
        max_y = min(height, int(np.ceil(max(ys))))
        if min_x >= max_x or min_y >= max_y:
            return None
        return min_x, min_y, max_x, max_y

    @staticmethod
    def _project_layer_corners(
        mvp: np.ndarray,
        width: int,
        height: int,
    ) -> tuple[list[tuple[float, float]], tuple[int, int, int, int] | None]:
        """Project unit quad corners through mvp into screen points and bbox."""
        corners_local = [
            np.array([-0.5, 0.5, 0.0, 1.0], dtype=np.float32),
            np.array([-0.5, -0.5, 0.0, 1.0], dtype=np.float32),
            np.array([0.5, -0.5, 0.0, 1.0], dtype=np.float32),
            np.array([0.5, 0.5, 0.0, 1.0], dtype=np.float32),
        ]
        dst_points = []
        for corner in corners_local:
            clip_p = mvp @ corner
            w_clip = clip_p[3] if abs(clip_p[3]) > 1e-6 else 1e-6
            ndc_x = clip_p[0] / w_clip
            ndc_y = clip_p[1] / w_clip
            screen_x = (ndc_x + 1.0) * 0.5 * width
            screen_y = (1.0 - ndc_y) * 0.5 * height
            dst_points.append((float(screen_x), float(screen_y)))
        return dst_points, RendererWarpHelper._layer_bounding_box(
            dst_points, width, height
        )


# Module-level aliases so existing call sites keep working unchanged.
find_perspective_coeffs = RendererWarpHelper.find_perspective_coeffs
_cached_perspective_coeffs = RendererWarpHelper._cached_perspective_coeffs
_layer_bounding_box = RendererWarpHelper._layer_bounding_box
_project_layer_corners = RendererWarpHelper._project_layer_corners

__all__ = [
    "RendererWarpHelper",
    "_cached_perspective_coeffs",
    "_layer_bounding_box",
    "_project_layer_corners",
    "find_perspective_coeffs",
]
