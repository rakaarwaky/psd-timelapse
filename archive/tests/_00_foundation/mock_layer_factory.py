"""
Module: mock_layer_factory.py

Tujuan:
    Menyediakan factory untuk membuat mock layer dengan pixel data yang dapat dikontrol untuk test operasi image processing.

Masalah:
    Test image processing membutuhkan layer dengan pixel content nyata; tanpa mock factory, setiap test harus buat sendiri.

Solusi:
    Factory yang menggunakan PIL untuk membuat mock layer image dengan warna, ukuran, dan pattern yang dikonfigurasi.
"""

from tests._00_foundation.domain_imports import (
    Adapter_Pillow_Image,
    LayerEntity,
    LayerId,
    LayerTransform,
    LayerZIndex,
    Vector2,
)


class MockGrid(LayerEntity):
    def __init__(self, uid, color, x, y, w, h, z, label=""):  # noqa: PLR0913
        transform = LayerTransform(
            position=Vector2(x, y),
            size=Vector2(w, h),
        )

        super().__init__(
            layer_id=LayerId(uid),
            name=f"Layer_{uid}",
            z_index=LayerZIndex(z),
            transform=transform,
            visible=True,
        )
        self.color = color
        self.w = w
        self.h = h
        self.label = label
        self.image_data = self._create_mock_image()

    def _create_mock_image(self):
        # Use ImageProcessingPort (Adapter_Pillow_Image) instead of direct PIL
        processor = Adapter_Pillow_Image()

        # Create blank RGBA image with background color
        img = processor.create_empty_image(self.w, self.h, self.color)

        # Draw border (keep fill as background color, only outline is black)
        img = processor.draw_rectangle(
            img,
            (0, 0),
            (self.w - 1, self.h - 1),
            self.color,  # Fix: Use actual background color, not transparent
            outline=(0, 0, 0, 255),
            width=2,
        )

        # Draw cross lines
        img = processor.draw_line(
            img, (0, 0), (self.w, self.h), (255, 255, 255, 128), width=2
        )
        img = processor.draw_line(
            img, (0, self.h), (self.w, 0), (255, 255, 255, 128), width=2
        )

        # Draw label if present
        if self.label:
            try:
                # Basic text drawing, default font
                img = processor.draw_text(img, (10, 10), self.label, (0, 0, 0, 255))
            except Exception:
                pass

        return img
