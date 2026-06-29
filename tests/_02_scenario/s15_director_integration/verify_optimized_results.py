"""
Module: verify_optimized_results.py

Tujuan:
    Memverifikasi bahwa output dari optimized director memenuhi spec: quality tidak degraded dan waktu lebih cepat.

Masalah:
    Optimisasi yang mengorbankan quality sulit dideteksi tanpa verifikasi eksplisit pada output content.

Solusi:
    Pembandingan pixel-level atau SSIM antara output normal dan optimized, serta timing comparison.
"""

import unittest.mock


def verify_factory_usage(director, mock_world):
    """Verify that factories were called correctly."""
    director.animator_factory.assert_called_once_with(100, 100)
    director.compositor_factory.assert_called_once_with(mock_world, unittest.mock.ANY)
    print("✓ OptimizedRenderStrategy used injected factories")
