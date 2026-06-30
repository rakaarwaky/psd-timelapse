"""
Module: mock_video_adapter.py

Tujuan:
    Menyediakan mock adapter video untuk menggantikan dependency FFmpeg dalam test skenario s07.

Masalah:
    FFmpeg adapter membutuhkan binary FFmpeg yang mungkin tidak tersedia di semua environment test.

Solusi:
    Mock adapter yang mengimplementasikan interface VideoRecorder tanpa memanggil FFmpeg.
"""

import os
from typing import Any


class MockVideoAdapter:
    """Mock adapter for video output — no real encoding needed in tests."""

    def __init__(self, *args):
        self.frames: list[Any] = []

    def write_frame(self, frame: Any, path: str) -> None:
        """Simulate writing a frame."""
        self.frames.append(frame)

    def finalize(self) -> None:
        """Simulate finalizing the video."""
        pass

    def add_frame(self, image: Any) -> None:
        """Alternative method name (FFmpeg compatibility)."""
        self.frames.append(image)

    def save(self) -> str | None:
        """Simulate saving."""
        return None
