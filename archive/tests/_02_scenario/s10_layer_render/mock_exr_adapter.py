"""
Module: mock_exr_adapter.py

Tujuan:
    Menyediakan mock adapter EXR untuk menggantikan dependency rendering ke file nyata dalam test s07.

Masalah:
    EXR adapter bergantung pada library native; tanpa mock, tes tidak bisa berjalan di CI/CD.

Solusi:
    Implementasi mock yang meniru interface EXR adapter nyata dengan data dummy in-memory.
"""

import os
from typing import Any

from tests._00_foundation.domain_imports import Adapter_Pillow_Image

_processor = Adapter_Pillow_Image()


class MockExrAdapter:
    """Mock adapter that writes PNG frame files for tests."""

    def __init__(self, *args):
        pass

    def write_frame(self, frame: Any, path: str) -> None:
        """Simulate writing a frame."""
        # Ensure parent directory exists
        os.makedirs(os.path.dirname(path), exist_ok=True)

        if path.lower().endswith(".png"):
            img = _processor.create_empty_image(1, 1, (0, 0, 0, 0))
            img.save(path)
            return

        with open(path, "w", encoding="utf-8") as f:
            f.write("mock_frame_data")
