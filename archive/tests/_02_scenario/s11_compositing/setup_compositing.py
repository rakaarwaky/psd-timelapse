"""
Module: setup_compositing.py

Tujuan:
    Menyediakan setup fixture untuk test skenario compositing (s08): inisialisasi env, component wiring, dan output dir.

Masalah:
    Setup tersebar antar file test menyebabkan inkonsistensi dalam environment dan sulit di-maintain.

Solusi:
    Memusat setup logic compositing di satu module yang di-import oleh semua file test s08.
"""

from tests._00_foundation.base_setup import PSD_PATH
from tests._00_foundation.helper_test_output import get_output_dir


def setup_compositing_env(test_case):
    """Initialize environment for compositing tests."""
    if not hasattr(test_case, "output_dir") or not test_case.output_dir:
        test_case.output_dir = get_output_dir(test_case)
    test_case.psd_path = str(PSD_PATH)

    print(f"\n[Compositing] Output: {test_case.output_dir}")
