"""
Module: Strategy_Render_CPU.py

Tujuan:
    Strategi eksekusi rendering menggunakan sumber daya CPU.

Masalah:
    Perlunya mekanisme pemilihan strategi render yang transparan bagi layer domain.

Solusi:
    Konkrit implementasi RenderStrategy yang menggunakan Pillow sebagai backend rendering default.
"""

import time
from typing import Any, Dict

from PIL import Image, ImageDraw, ImageFilter

from . import RenderStrategy


class Strategy_Render_CPU(RenderStrategy):
    """CPU-based rendering menggunakan Pillow"""

    def __init__(self):
        self.name = "CPU_Render_Strategy"
        self.version = "2.0.0"

    def render(self, data: Dict[str, Any]) -> Dict[str, Any]:
        print(f"[{self.name}] Memulai rendering di CPU...")

        start_time = time.time()

        # Real Pillow rendering
        width, height = data.get("dimensions", (1920, 1080))
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Draw content based on data
        bg_color = data.get("bg_color", (30, 30, 30, 255))
        img.paste(Image.new("RGBA", (width, height), bg_color))

        # Draw frame number if provided
        frame_num = data.get("frame_number", 0)
        draw.rectangle([10, 10, 120, 50], fill=(60, 60, 60, 200))
        draw.text((20, 15), f"Frame {frame_num}", fill=(255, 255, 255))

        # Apply subtle blur if requested
        if data.get("apply_blur", False):
            img = img.filter(
                ImageFilter.GaussianBlur(radius=data.get("blur_radius", 1))
            )

        elapsed = time.time() - start_time
        print(
            f"[{self.name}] Rendering selesai dalam {elapsed:.2f} detik ({width}x{height})"
        )

        return {
            "image": img,
            "format": "RGBA",
            "dimensions": (width, height),
            "frame_number": frame_num,
            "render_time": elapsed,
        }

    def get_performance_metrics(self) -> Dict[str, float]:
        return {
            "strategy": self.name,
            "type": "CPU",
            "estimated_speed": 1.0,  # Baseline
            "memory_efficiency": 0.9,
            "accuracy": 0.95,
        }
