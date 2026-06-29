"""
Module: helper_video_output.py

Tujuan:
    Helper class for creating video and PNG outputs from test frames.

Masalah:
    Direct imports of PIL/cv2/numpy in tests violate infrastructure isolation.

Solusi:
    Use production-grade VideoPort and ImageProcessingPort (Pillow/FFmpeg adapters).
"""

import os

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    FFmpegVideoAdapter,
)

_image_engine = Adapter_Pillow_Image()
_video_engine = FFmpegVideoAdapter()


class VideoTestHelper:
    """Helper for creating video outputs using production infrastructure."""

    def __init__(  # noqa: PLR0913
        self,
        output_dir: str,
        filename_base: str,
        fps: int = 30,
        width: int = 800,
        height: int = 600,
        save_pngs: bool = True,
    ):
        self.output_dir = output_dir
        self.fps = fps
        self.width = width
        self.height = height
        self.save_pngs = save_pngs

        os.makedirs(output_dir, exist_ok=True)

        self.video_path = os.path.join(output_dir, f"{filename_base}.mp4")
        self.png_dir = output_dir

        # Start recording session via production adapter
        _video_engine.start_recording(self.video_path, (width, height), fps=fps)
        self.frame_count = 0

    def write_frame(self, image: object, save_to_gif: bool = False) -> None:
        """Write a frame to video and optionally save as PNG."""
        # 1. Video
        _video_engine.add_frame(image)

        # 2. PNG sequence
        if self.save_pngs:
            png_path = os.path.join(self.png_dir, f"frame_{self.frame_count:05d}.png")
            # Image is already a PIL object (usually), but we can use the engine if needed
            # For simplicity and isolation, we save it directly since PIL objects are ImageLike
            if hasattr(image, "save"):
                image.save(png_path)

        self.frame_count += 1

    def finalize(self) -> None:
        """Finalize video saving."""
        _video_engine.save()
        print(f"✅ Video saved: {self.video_path} ({self.frame_count} frames)")
