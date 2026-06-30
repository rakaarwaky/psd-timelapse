"""
Module: Adapter_Exr_Output.py

Tujuan:
    Adapter untuk ekspor sequence frame ke format OpenEXR (High Dynamic Range).

Masalah:
    Kebutuhan menyimpan data gambar dengan presisi tinggi (float32) untuk keperluan post-production profesional.

Solusi:
    Implementasi AdapterExrOutput menggunakan library OpenEXR dan Imath untuk menulis frame RGBA 32-bit.
"""

from __future__ import annotations

import os
from typing import Any

try:
    import numpy as np
except ImportError:
    np = None  # type: ignore[assignment]

try:
    import Imath  # type: ignore[import-not-found]
    import OpenEXR  # type: ignore[import-not-found]
except ImportError:
    OpenEXR = Any
    Imath = Any

try:
    from PIL import Image
except ImportError:
    Image = Any  # type: ignore[assignment]

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    FrameData,
    FrameOutputPort,
)


class AdapterExrOutput(FrameOutputPort, AdapterMixin):
    """
    Adapter for writing EXR frame sequences.

    Implements FrameOutputPort.
    """

    def __init__(self, output_dir: str, width: int, height: int):
        self.output_dir = output_dir
        self.width = width
        self.height = height
        self.frames_written = 0

        os.makedirs(output_dir, exist_ok=True)

    def write_frame(self, frame_data: FrameData, output_path: str) -> None:  # type: ignore[valid-type]
        """
        Write a single frame to EXR.

        Handles blank, active, and hold frames appropriately.
        """
        if OpenEXR is None:
            raise ImportError("OpenEXR is required for EXR export")

        if frame_data.frame_type == "blank":  # type: ignore[union-attr]
            self._write_blank_frame(output_path)
        elif frame_data.image is not None:  # type: ignore[union-attr]
            self._write_image_frame(frame_data.image, output_path)  # type: ignore[union-attr]

        self.frames_written += 1

    def _write_blank_frame(self, path: str) -> None:
        """Write transparent/blank EXR frame."""
        header = OpenEXR.Header(self.width, self.height)
        float_chan = Imath.Channel(Imath.PixelType(Imath.PixelType.FLOAT))
        header["channels"] = dict([(c, float_chan) for c in "RGBA"])

        out = OpenEXR.OutputFile(path, header)
        zero_data = np.zeros((self.height, self.width), dtype=np.float32).tobytes()

        out.writePixels(
            {"R": zero_data, "G": zero_data, "B": zero_data, "A": zero_data}
        )
        out.close()

    def _write_image_frame(self, image: Image.Image, path: str) -> None:
        """Write PIL image as EXR frame."""
        # Convert PIL to numpy float32
        img_np = np.array(image.convert("RGBA")).astype(np.float32) / 255.0

        header = OpenEXR.Header(self.width, self.height)
        float_chan = Imath.Channel(Imath.PixelType(Imath.PixelType.FLOAT))
        header["channels"] = dict([(c, float_chan) for c in "RGBA"])

        out = OpenEXR.OutputFile(path, header)

        # Create canvas and paste image
        canvas = np.zeros((self.height, self.width, 4), dtype=np.float32)

        h, w = img_np.shape[:2]
        if h <= self.height and w <= self.width:
            canvas[:h, :w] = img_np

        out.writePixels(
            {
                "R": canvas[:, :, 0].tobytes(),
                "G": canvas[:, :, 1].tobytes(),
                "B": canvas[:, :, 2].tobytes(),
                "A": canvas[:, :, 3].tobytes(),
            }
        )
        out.close()

    def finalize(self) -> str:
        """Finalize and return output directory."""
        return self.output_dir

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="EXR Output Adapter",
            version="1.0.0",
            library_name="OpenEXR",
            library_version="N/A",
            capabilities=("exr_export", "frame_sequence"),
        )

    def health_check(self) -> bool:
        """Check if OpenEXR and numpy are available."""
        if np is None:
            return False
        try:
            import OpenEXR

            return True
        except ImportError:
            return False


def create_exr_output_adapter(
    output_dir: str,
    width: int = 1080,
    height: int = 1920,
) -> AdapterExrOutput:
    """Factory for AdapterExrOutput."""
    return AdapterExrOutput(output_dir, width, height)
