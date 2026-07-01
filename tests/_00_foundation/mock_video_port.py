"""
Module: mock_video_port.py

Tujuan:
    Menyediakan mock untuk VideoOutputPort yang merekam frame data tanpa menulis ke file video nyata.

Masalah:
    Video port nyata membutuhkan FFmpeg dan menulis ke disk; tanpa mock, test lambat dan meninggalkan artifact.

Solusi:
    Mock yang mengimplementasikan VideoOutputPort interface dan menyimpan frame data in-memory untuk verifikasi.
"""

import os
from typing import Any

from tests._00_foundation.domain_imports import VideoPort


class MockVideoPort(VideoPort):
    """Mock video port that simulates video recording without actual encoding."""

    def __init__(self):
        self.recorded_path = None
        self._frame_count = 0
        self._duration = 0.0

    def start_recording(self, path, viewport, codec="mpeg4"):
        self.recorded_path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Create empty file to ensure existence check passes
        with open(path, "w") as f:
            f.write("mock_video_header")

    def add_frame(self, image: Any) -> None:
        self._frame_count += 1
        self._duration += 0.1  # Mock

    def add_frames(self, images: list[Any]) -> None:
        self._frame_count += len(images)
        self._duration += len(images) * 0.1

    def save(self) -> str:
        return self.recorded_path if self.recorded_path else ""

    def cancel(self) -> None:
        pass

    @property
    def frame_count(self) -> int:
        return self._frame_count

    @property
    def duration(self) -> float:
        return self._duration

    def get_progress(self) -> dict[str, Any]:
        return {"frame_count": self._frame_count, "duration": self._duration}

    def save_with_layers(
        self,
        static_layer: Any,
        dynamic_frames: list[Any],
        output_path: str,
        fps: int = 30,
    ) -> str:
        # For optimized strategy, but we can implement it simply
        with open(output_path, "w") as f:
            f.write("mock_video_output")
        return output_path
