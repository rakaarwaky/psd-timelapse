"""
Module: setup_layer_render.py

Tujuan:
    Menyediakan setup fixture untuk test skenario layer render (s07): inisialisasi env, mocks, dan output dir.

Masalah:
    Setup yang tersebar di banyak file test menyebabkan duplikasi dan sulit di-maintain.

Solusi:
    Memusat setup logic di satu module yang di-import oleh semua test file s07.
"""

import os
import shutil

from tests._00_foundation.helper_test_output import get_output_dir


def setup_layer_render_env(test_instance):
    """Initialize test output environment."""
    test_instance.output_dir = get_output_dir(test_instance)

    # Path utility from domain_imports
    from tests._00_foundation.domain_imports import MediaOutputPath  # noqa: PLC0415

    test_instance.output_path = MediaOutputPath(
        base_path=str(test_instance.output_dir), project_id="."
    )

    if os.path.exists(test_instance.output_dir):
        shutil.rmtree(test_instance.output_dir)
    os.makedirs(test_instance.output_dir, exist_ok=True)
