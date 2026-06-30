"""
Module: Adapter_MoviePy.py

Tujuan:
    Adapter untuk encoding video menggunakan library MoviePy.

Masalah:
    Penyediaan alternatif encoding yang lebih high-level dan mudah diintegrasikan dengan library Python lainnya.

Solusi:
    AdapterMoviePy yang mengumpulkan frame dalam memori dan menggunakan ImageSequenceClip untuk ekspor video akhir.
"""

from __future__ import annotations

import os
from typing import Any

import numpy as np

try:
    from moviepy import ImageSequenceClip

    HAS_MOVIEPY = True
except ImportError:
    HAS_MOVIEPY = False

try:
    from PIL import Image

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    VideoPort,
)


class AdapterMoviePy(VideoPort, AdapterMixin):
    """
    Adapter for video encoding using MoviePy library.
    Accumulates frames and exports to MP4 format.
    """

    def __init__(self, prefer_nvenc: bool = True):
        self._frames: list[np.ndarray] = []
        self._output_path: str | None = None
        self._viewport: Any | None = None
        self._is_recording: bool = False

        # Simple codec selection
        self._codec = "mpeg4"
        if prefer_nvenc:
            self._codec = "h264_nvenc"  # Optimistic approach

    def start_recording(
        self, output_path: str, viewport: Any, codec: str = "mpeg4"
    ) -> None:
        """Initialize video recording session."""
        self._frames = []
        self._output_path = output_path
        self._viewport = viewport
        self._codec = codec
        self._is_recording = True

        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def add_frame(self, image: Any) -> None:
        """Add a frame to the video stream."""
        if not self._is_recording:
            raise RuntimeError("Recording not started")

        if hasattr(image, "convert"):  # PIL Image
            frame_array = np.array(image.convert("RGB"))
        elif isinstance(image, np.ndarray):
            frame_array = image
        else:
            raise ValueError(f"Unsupported image type: {type(image)}")

        self._frames.append(frame_array)

    def add_frames(self, images: list[Any]) -> None:
        """Add multiple frames at once."""
        for img in images:
            self.add_frame(img)

    def save(self) -> str:
        """Finalize and save the video file."""
        if not self._is_recording or not self._frames:
            raise RuntimeError("Cannot save: Recording not started or empty")

        if not HAS_MOVIEPY:
            raise ImportError("MoviePy not installed")

        fps = (
            self._viewport.fps
            if self._viewport and hasattr(self._viewport, "fps")
            else 30
        )
        clip = ImageSequenceClip(self._frames, fps=fps)

        try:
            clip.write_videofile(
                self._output_path,
                codec=self._codec,
                audio=False,
                verbose=False,
                logger=None,
            )
        except Exception:
            # Fallback to mpeg4 if nvenc fails or generic error
            print("MoviePy: Falling back to mpeg4")
            clip.write_videofile(self._output_path, codec="mpeg4", audio=False)

        clip.close()
        self._is_recording = False
        return self._output_path  # type: ignore[return-value]

    def cancel(self) -> None:
        """Cancel recording and clean up resources."""
        self._frames = []
        self._is_recording = False
        self._output_path = None

    @property
    def frame_count(self) -> int:
        return len(self._frames)

    @property
    def duration(self) -> float:
        if not self._viewport or not hasattr(self._viewport, "fps"):
            return 0.0
        return self.frame_count / self._viewport.fps if self._viewport.fps > 0 else 0.0

    def get_progress(self) -> dict[str, Any]:
        estimated_size = 0
        if self._frames:
            frame_bytes = self._frames[0].nbytes
            estimated_size = (frame_bytes * len(self._frames) * 0.1) / (1024 * 1024)

        return {
            "frame_count": self.frame_count,
            "duration": self.duration,
            "estimated_size_mb": round(estimated_size, 2),
            "is_recording": self._is_recording,
        }

    # NOTE: save_with_layers ommitted/simplified for now as it depended on external concerns
    # Logic should be handled by Compositor, not Video Encoding Adapter if possible.

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="MoviePy Encoder",
            version="1.0.0",
            library_name="moviepy",
            library_version="N/A",
            capabilities=("video_encoding", "mp4_export", "numpy_frames"),
        )

    def health_check(self) -> bool:
        """Check if MoviePy is available."""
        return HAS_MOVIEPY and HAS_PILLOW
