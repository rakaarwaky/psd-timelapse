"""
Module: Adapter_Png_Debug.py

Tujuan:
    Implementasi VisualDebuggerPort yang menyimpan frame debug ke file PNG.

Masalah:
    Dibutuhkan cara untuk memverifikasi langkah-langkah rendering secara visual dengan menyimpan 'snapshot' state ke disk.

Solusi:
    Adapter_Png_Debug menyediakan metode untuk menyimpan numpy array atau Image object ke direktori debug khusus dengan timestamp.
"""

import os
from typing import Any

from PIL import Image, ImageDraw

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    VisualDebuggerPort,
)


class AdapterPngDebug(VisualDebuggerPort, AdapterMixin):
    """
    Saves visual artifacts as PNG files.
    """

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self.frame_count = 0

        os.makedirs(output_dir, exist_ok=True)
        print(f"📸 Visual Debugger initialized: {output_dir}")

    def capture_frame(self, image: Any, name: str | None = None) -> None:
        """Save image as PNG."""
        frame_name = name if name else f"frame_{self.frame_count:05d}"
        path = os.path.join(self.output_dir, f"{frame_name}.png")

        try:
            # Handle PIL Image
            if hasattr(image, "save"):
                image.save(path)
            # Handle generic with valid string representation (e.g. paths)
            elif isinstance(image, str) and os.path.exists(image):
                # If it's a file path, valid only if we copy?
                # For now assume we receive object-to-render
                pass
            else:
                print(f"⚠️ Unsupported image format: {type(image)}")
                return

            if not name:
                self.frame_count += 1

        except Exception as e:
            print(f"❌ Failed to capture frame: {e}")

    def capture_state(
        self, state_data: dict[str, Any], name: str = "state_dump"
    ) -> None:
        """Visualize dictionary state as a text-image PNG."""
        # Simple Key-Value Visualization
        img = Image.new("RGB", (800, 600), color=(30, 30, 30))
        draw = ImageDraw.Draw(img)

        # Draw Text
        y = 20
        for k, v in state_data.items():
            text = f"{k}: {v}"
            draw.text((20, y), text, fill=(200, 200, 200))
            y += 30

        self.capture_frame(img, name=name)

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="PNG Visual Debugger",
            version="1.0.0",
            library_name="Pillow",
            library_version="N/A",
            capabilities=("visual_debugging", "screenshots", "state_visualization"),
        )

    def health_check(self) -> bool:
        """Check if Pillow is available."""
        try:
            from PIL import Image

            return True
        except ImportError:
            return False
