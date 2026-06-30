"""
Module: pillow_adapter.py

Tujuan:
    Implementasi ImageLibraryPort menggunakan library Pillow (PIL).

Masalah:
    Operasi manipulasi gambar dasar (resize, crop, save) diperlukan di seluruh lapisan infrastruktur.

Solusi:
    PillowImageAdapter menyediakan interface standar untuk operasi gambar yang didukung oleh library Pillow.
"""

from typing import Any, Tuple
from PIL import Image
import numpy as np

try:
    import cv2

    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

from src.infrastructure._03_external.external_protocol import ImageLibraryPort


class PillowImageAdapter(ImageLibraryPort):
    """
    Adapter for PIL (Pillow) with optional OpenCV enhancements (hidden from Core).
    """

    def create_image(self, mode: str, size: Tuple[int, int], color: Any = 0) -> Any:
        return Image.new(mode, size, color)

    def open_image(self, path: str) -> Any:
        return Image.open(path)

    def save_image(self, image: Any, path: str, format: str | None = None) -> None:
        image.save(path, format=format)

    def resize(self, image: Any, size: Tuple[int, int], resample: Any = None) -> Any:
        if resample is None:
            resample = Image.LANCZOS
        return image.resize(size, resample=resample)

    def paste(
        self,
        dest_image: Any,
        source_image: Any,
        box: Tuple[int, int] | None = None,
        mask: Any = None,
    ) -> None:
        dest_image.paste(source_image, box, mask)

    def alpha_composite(
        self,
        dest_image: Any,
        source_image: Any,
        dest_pos: Tuple[int, int] = (0, 0),
        source_offset: Tuple[int, int] = (0, 0),
    ) -> Any:
        """Alpha composite with offsets."""
        # For simplicity and correctness with varying sizes/offsets
        if (
            dest_pos == (0, 0)
            and source_offset == (0, 0)
            and dest_image.size == source_image.size
        ):
            return Image.alpha_composite(dest_image, source_image)

        # Fallback: paste source onto a blank canvas of dest size, then alpha composite
        temp = Image.new("RGBA", dest_image.size, (0, 0, 0, 0))
        temp.paste(source_image, dest_pos)
        return Image.alpha_composite(dest_image, temp)

    def draw_rectangle(
        self,
        image: Any,
        box: Tuple[int, int, int, int],
        fill: Any = None,
        outline: Any = None,
    ) -> None:
        from PIL import ImageDraw

        draw = ImageDraw.Draw(image)
        draw.rectangle(box, fill=fill, outline=outline)

    def draw_ellipse(
        self,
        image: Any,
        box: Tuple[int, int, int, int],
        fill: Any = None,
        outline: Any = None,
    ) -> None:
        from PIL import ImageDraw

        draw = ImageDraw.Draw(image)
        draw.ellipse(box, fill=fill, outline=outline)

    def copy(self, image: Any) -> Any:
        return image.copy()

    def composite_with_mask(self, image1: Any, image2: Any, mask: Any) -> Any:
        return Image.composite(image1, image2, mask)

    def get_size(self, image: Any) -> Tuple[int, int]:
        return image.size

    def crop(self, image: Any, box: Tuple[int, int, int, int]) -> Any:
        return image.crop(box)

    def to_numpy(self, image: Any) -> Any:
        return np.array(image)

    def from_numpy(self, array: Any) -> Any:
        return Image.fromarray(array)

    def apply_subpixel_shift(
        self, image: Any, shift_x: float, shift_y: float, padding: int = 2
    ) -> Tuple[Any, Tuple[int, int]]:
        """
        Apply sub-pixel shift.
        Uses OpenCV warpAffine if available, otherwise no-op fallback (or could implement bilinear interpolation manually).
        """
        if not CV2_AVAILABLE:
            return image, (0, 0)

        # Convert to OpenCV (numpy)
        img_np = np.array(image)

        # Add Padding with constant zero (transparent black)
        if padding > 0:
            img_np = cv2.copyMakeBorder(
                img_np,
                padding,
                padding,
                padding,
                padding,
                cv2.BORDER_CONSTANT,
                value=0,
            )

        height, width = img_np.shape[:2]

        # Transformation Matrix
        matrix = np.array([[1, 0, shift_x], [0, 1, shift_y]], dtype=np.float32)

        # Apply Warp
        warped = cv2.warpAffine(
            img_np,
            matrix,
            (width, height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )

        return Image.fromarray(warped), (-padding, -padding)

    def enhance_opacity(self, image: Any, opacity: float) -> Any:
        """
        Reduce opacity of an image.
        opacity: 0.0 to 1.0
        """
        if opacity >= 1.0:
            return image

        img = image
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        r, g, b, a = img.split()
        a = a.point(lambda x: int(x * opacity))
        return Image.merge("RGBA", (r, g, b, a))

    def draw_circle(
        self,
        image: Any,
        center: Tuple[float, float],
        radius: float,
        color: Any,
        width: int = 1,
    ) -> None:
        """
        Draw a circle on the image (in-place).
        """
        from PIL import ImageDraw

        draw = ImageDraw.Draw(image)

        x, y = center
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius), outline=color, width=width
        )
