"""
Module: setup_drag_and_drop.py

Tujuan:
    Menyediakan setup fixture untuk test skenario drag-and-drop (s16): env, factories, dan cleanup.

Masalah:
    Setup drag-and-drop membutuhkan banyak mock; tanpa terpusat, setiap test harus setup dari awal.

Solusi:
    Memusat setup dan teardown logic untuk test s16 sehingga setiap test dapat focus pada assertion.
"""

from tests._00_foundation.helper_test_output import get_output_dir
from tests._00_foundation.helper_video_output import VideoTestHelper


def setup_drag_test(test_case):
    """Initialize output and video helper."""
    if not hasattr(test_case, "output_dir") or not test_case.output_dir:
        test_case.output_dir = get_output_dir(test_case)  # Auto-detect!

    test_case.helper = VideoTestHelper(
        output_dir=str(test_case.output_dir),
        filename_base=test_case.output_dir.name,
        fps=30,
        width=800,
        height=600,
    )
    print(f"\n[VisualTest] Output: {test_case.output_dir}")
