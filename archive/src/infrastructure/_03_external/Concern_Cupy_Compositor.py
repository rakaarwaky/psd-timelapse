"""
Module: Concern_Cupy_Compositor.py

Tujuan:
    Operasi perataan layer (alpha blending) berbasis GPU.

Masalah:
    Melakukan komposit ribuan layer transparan di CPU sangat memakan waktu.

Solusi:
    Kernel CUDA kustom (blend_overlay) untuk melakukan alpha blending paralel antar CuPy arrays.
"""

import cupy as cp  # type: ignore[import-not-found]

from domain.ports.render.compositor_port import CompositorPort  # type: ignore[import-not-found]


class CupyCompositor(CompositorPort):  # type: ignore[misc]
    """GPU-accelerated compositor using CUDA kernels via CuPy."""

    def __init__(self) -> None:
        """Initialize with optimized CUDA alpha blending kernel."""
        # Optimized CUDA Alpha Blending Kernel with opacity support
        # Assumes Float32 RGBA (0.0-1.0)
        self.kernel_code = r"""
        extern "c" __global__
        void blend_overlay(
            float* canvas,
            const float* overlay,
            int overlay_w, int overlay_h,
            int canvas_w, int canvas_h,
            int offset_x, int offset_y,
            float opacity
        ) {
            int x = blockIdx.x * blockDim.x + threadIdx.x;
            int y = blockIdx.y * blockDim.y + threadIdx.y;

            if (x >= overlay_w || y >= overlay_h) return;

            // Calculate coordinates on canvas
            int cx = offset_x + x;
            int cy = offset_y + y;

            if (cx < 0 || cx >= canvas_w || cy < 0 || cy >= canvas_h) return;

            int overlay_idx = (y * overlay_w + x) * 4;
            int canvas_idx = (cy * canvas_w + cx) * 4;

            // Load overlay
            float or_ = overlay[overlay_idx];
            float og_ = overlay[overlay_idx + 1];
            float ob_ = overlay[overlay_idx + 2];
            float oa_ = overlay[overlay_idx + 3] * opacity;  // Apply opacity multiplier

            // Optimization: If transparent, skip
            if (oa_ <= 0.001f) return;

            // Load canvas
            float Cr = canvas[canvas_idx];
            float Cg = canvas[canvas_idx + 1];
            float Cb = canvas[canvas_idx + 2];
            float Ca = canvas[canvas_idx + 3];

            // "Normal" Blend Mode (Source Over) - Porter-Duff
            float out_a = oa_ + Ca * (1.0f - oa_);

            if (out_a > 0.0f) {
                float term2 = Ca * (1.0f - oa_);

                canvas[canvas_idx]     = (or_ * oa_ + Cr * term2) / out_a;
                canvas[canvas_idx + 1] = (og_ * oa_ + Cg * term2) / out_a;
                canvas[canvas_idx + 2] = (ob_ * oa_ + Cb * term2) / out_a;
                canvas[canvas_idx + 3] = out_a;
            }
        }
        """
        self.blend_kernel = cp.RawKernel(self.kernel_code, "blend_overlay")

    def calculate_blend(
        self,
        canvas_arr: cp.ndarray,
        overlay_arr: cp.ndarray,
        x: int,
        y: int,
        opacity: float = 1.0,
    ) -> None:
        """
        Blend overlay_arr onto canvas_arr at (x, y) in-place.

        Args:
            canvas_arr: CuPy array (h, w, 4) float32 - destination
            overlay_arr: CuPy array (h, w, 4) float32 - source
            x: X offset position
            y: Y offset position
            opacity: Opacity multiplier (0.0 to 1.0), default 1.0
        """
        overlay_h, overlay_w, _ = overlay_arr.shape
        canvas_h, canvas_w, _ = canvas_arr.shape

        block = (32, 32, 1)
        grid = ((overlay_w + 31) // 32, (overlay_h + 31) // 32, 1)

        self.blend_kernel(
            grid,
            block,
            (
                canvas_arr,
                overlay_arr,
                overlay_w,
                overlay_h,
                canvas_w,
                canvas_h,
                x,
                y,
                opacity,
            ),
        )

    def is_available(self) -> bool:
        """Check if GPU backend is available."""
        return True  # Already requires CuPy import to instantiate
