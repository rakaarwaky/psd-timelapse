"""
Module: Adapter_Pillow_Image.py

Tujuan:
    Implementasi ImageProcessingPort untuk manipulasi gambar berbasis CPU.

Masalah:
    Layer domain membutuhkan fungsi dasar pengolahan gambar (resize, blur, draw) yang independen dari library tertentu.

Solusi:
    Adapter_Pillow_Image menyediakan wrapper fungsi Pillow untuk segala kebutuhan pemrosesan gambar di tingkat infrastruktur.
"""

from typing import Any

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    ImageProcessingPort,
)

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter  # type: ignore

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False
    Image = None

try:
    import numpy as np

    HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore[assignment]
    HAS_NUMPY = False


class Adapter_Pillow_Image(ImageProcessingPort, AdapterMixin):
    """
    PIL/Pillow-based implementation of ImageProcessingPort.

    This is the default CPU-based image processing backend.
    For GPU acceleration, use CupyImageAdapter instead.
    """

    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow is required: pip install Pillow")

    def open_image(self, path: str) -> Any:
        """Open an image from file path."""
        if not HAS_PILLOW:
            raise ImportError("Pillow is not installed.")
        return Image.open(path)

    def save_image(self, image: Any, path: str) -> None:
        """Save an image to file path."""
        image.save(path)

    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> Any:
        """Create a blank RGBA canvas."""
        return Image.new(mode, (width, height), color)

    def create_canvas(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Any:
        """Deprecated: use create_empty_image."""
        return self.create_empty_image(width, height, color)

    def resize(
        self, image: Any, size: tuple[int, int], resampling_method: str = "LANCZOS"
    ) -> Any:
        """Resize image using specified resampling method."""
        resample_map = {
            "lanczos": Image.Resampling.LANCZOS,
            "bilinear": Image.Resampling.BILINEAR,
            "bicubic": Image.Resampling.BICUBIC,
            "nearest": Image.Resampling.NEAREST,
        }
        method = resample_map.get(resampling_method.lower(), Image.Resampling.LANCZOS)
        return image.resize(size, method)

    def paste_image(
        self,
        target: Any,
        source: Any,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> Any:
        """Paste source onto target at position."""
        result = target.copy()
        if use_alpha and source.mode == "RGBA":
            result.paste(source, position, source)
        else:
            result.paste(source, position)
        return result

    def paste(
        self,
        target: Any,
        source: Any,
        position: tuple[int, int],
        mask: Any | None = None,
    ) -> Any:
        """Legacy paste for media port compat."""
        result = target.copy()
        result.paste(source, position, mask)
        return result

    def apply_mask(self, image: Any, mask: Any) -> Any:
        """Apply alpha mask to image."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")

        # Split channels
        r, g, b, a = image.split()

        # Combine original alpha with mask
        mask_l = mask.convert("L")
        new_alpha = ImageChops.multiply(a, mask_l)

        # Merge back
        return Image.merge("RGBA", (r, g, b, new_alpha))

    def gaussian_blur(self, image: Any, radius: float) -> Any:
        """Apply Gaussian blur to image."""
        return image.filter(ImageFilter.GaussianBlur(radius=radius))

    def draw_line(
        self,
        image: Any,
        start: tuple[int, int],
        end: tuple[int, int],
        color: tuple[int, int, int, int],
        width: int = 1,
    ) -> Any:
        """Draw line on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.line([start, end], fill=color, width=width)
        return result

    def draw_ellipse(
        self,
        image: Any,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        width: int = 1,
        fill: bool = False,
    ) -> Any:
        """Draw ellipse on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        if fill:
            draw.ellipse([top_left, bottom_right], fill=color)
        else:
            draw.ellipse([top_left, bottom_right], outline=color, width=width)
        return result

    def draw_brush_cursor(
        self,
        image: Any,
        x: float,
        y: float,
        radius: float,
        color: Any = (255, 255, 255, 255),
    ) -> Any:
        """Convenience method for drawing a brush cursor (circle)."""
        top_left = (int(x - radius), int(y - radius))
        bottom_right = (int(x + radius), int(y + radius))
        return self.draw_ellipse(image, top_left, bottom_right, color, width=2)

    def draw_rectangle(
        self,
        image: Any,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> Any:
        """Draw rectangle on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.rectangle(
            [top_left, bottom_right], fill=color, outline=outline, width=width
        )
        return result

    def draw_text(
        self,
        image: Any,
        position: tuple[int, int],
        text: str,
        color: tuple[int, int, int, int],
        font_size: int = 20,
    ) -> Any:
        """Draw text on image using default font."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        try:
            from PIL import ImageFont

            font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size
            )
        except Exception:
            try:
                from PIL import ImageFont

                font = ImageFont.load_default(size=font_size)
            except Exception:
                font = None
        draw.text(position, text, fill=color, font=font)
        return result

    def generate_placeholder(
        self,
        width: int,
        height: int,
        text: str,
        path: str | None = None,
    ) -> Any:
        """Generate a placeholder image with gradient and text."""
        # Simple blue/black gradient
        base = Image.new("RGB", (width, height), (30, 30, 30))
        draw = ImageDraw.Draw(base)

        # Add some color
        draw.rectangle([0, 0, width, 10], fill=(100, 150, 255))

        # Add text
        draw.text((20, height // 2), f"PLACEHOLDER: {text}", fill=(255, 255, 255))

        if path:
            base.save(path)

        return base

    def get_size(self, image: Any) -> tuple[int, int]:
        """Get image dimensions (width, height)."""
        return image.size

    def copy_image(self, image: Any) -> Any:
        """Create a copy of the image."""
        return image.copy()

    def copy(self, image: Any) -> Any:
        """Legacy copy."""
        return self.copy_image(image)

    def to_numpy(self, image: Any) -> Any:
        """Convert PIL Image to numpy array."""
        if not HAS_NUMPY:
            raise ImportError("NumPy is required for to_numpy: pip install numpy")
        return np.array(image)

    def from_numpy(self, data: Any, mode: str = "RGBA") -> Any:
        """Create PIL Image from numpy array."""
        return Image.fromarray(data, mode=mode)

    def split_channels(self, image: Any) -> tuple[Any, ...]:
        """Split image into individual channels."""
        return image.split()

    def merge_channels(self, channels: tuple[Any, ...], mode: str = "RGBA") -> Any:
        """Merge channels back into image."""
        return Image.merge(mode, channels)

    def blend_velocity_layer(
        self,
        buffer: Any,
        alpha_mask_image: Any,
        position: tuple[int, int],
        velocity_vector: tuple[float, float, float],
    ) -> Any:
        """
        Blend a layer's velocity into a velocity buffer using its alpha mask.
        Optimized for NumPy based velocity maps.
        """
        if not HAS_NUMPY:
            raise ImportError("NumPy required for velocity blending")

        pos_x, pos_y = position
        height, width = buffer.shape[:2]

        # Convert Image to NumPy Alpha Mask
        layer_np = np.array(alpha_mask_image.convert("RGBA"), dtype=np.float32) / 255.0
        alpha_mask = layer_np[:, :, 3]

        h_l, w_l = alpha_mask.shape

        # Calculate intersection
        x1 = max(0, pos_x)
        y1 = max(0, pos_y)
        x2 = min(width, pos_x + w_l)
        y2 = min(height, pos_y + h_l)

        if x2 <= x1 or y2 <= y1:
            return buffer

        # Source bounds
        sx1 = x1 - pos_x
        sy1 = y1 - pos_y
        sx2 = sx1 + (x2 - x1)
        sy2 = sy1 + (y2 - y1)

        # Slice destination and source
        dest_slice = buffer[y1:y2, x1:x2]
        alpha_slice = alpha_mask[sy1:sy2, sx1:sx2]

        alpha_broadcast = alpha_slice[:, :, np.newaxis]
        vel_pixel = np.array(velocity_vector, dtype=np.float32)

        # Alpha Blending
        dest_slice[:] = (vel_pixel * alpha_broadcast) + (
            dest_slice * (1.0 - alpha_broadcast)
        )
        return buffer

    def apply_subpixel_shift(
        self, image: Any, shift_x: float, shift_y: float, padding: int = 2
    ) -> tuple[Any, tuple[int, int]]:
        """Apply sub-pixel shift to image."""
        try:
            import cv2
            import numpy as np

            CV2_AVAILABLE = True
        except ImportError:
            CV2_AVAILABLE = False

        if not CV2_AVAILABLE:
            return image, (0, 0)

        img_np = np.array(image)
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
        matrix = np.array([[1, 0, shift_x], [0, 1, shift_y]], dtype=np.float32)
        warped = cv2.warpAffine(
            img_np,
            matrix,
            (width, height),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0,
        )
        return Image.fromarray(warped), (-padding, -padding)

    def convert_mode(self, image: Any, mode: str = "RGBA") -> Any:
        """Convert image to the specified color mode."""
        return image.convert(mode)

    def apply_motion_blur(
        self, image: Any, velocity: Any
    ) -> tuple[Any, tuple[int, int]]:
        """Apply motion blur effect."""
        EPSILON = 1e-6
        MIN_BLUR_SPEED = 5.0

        if not velocity or (abs(velocity.x) < EPSILON and abs(velocity.y) < EPSILON):
            return image, (0, 0)

        speed = (velocity.x**2 + velocity.y**2) ** 0.5
        if speed < MIN_BLUR_SPEED:
            return image, (0, 0)

        try:
            import numpy as np
        except ImportError:
            return image, (0, 0)

        num_samples = min(16, max(2, int(speed / 1.0)))
        img_rgba = np.array(image.convert("RGBA"), dtype=np.float32)
        h, w = img_rgba.shape[:2]

        pad_x = int(abs(velocity.x)) + 1
        pad_y = int(abs(velocity.y)) + 1
        padded_h = h + pad_y * 2
        padded_w = w + pad_x * 2
        accumulator = np.zeros((padded_h, padded_w, 4), dtype=np.float32)

        for i in range(num_samples):
            t = i / (num_samples - 1) if num_samples > 1 else 0
            offset_x = int(-velocity.x * t)
            offset_y = int(-velocity.y * t)
            paste_x = pad_x + offset_x
            paste_y = pad_y + offset_y
            accumulator[paste_y : paste_y + h, paste_x : paste_x + w] += img_rgba

        accumulator /= num_samples
        result_rgba = np.clip(accumulator, 0, 255).astype(np.uint8)
        return Image.fromarray(result_rgba, mode="RGBA"), (-pad_x, -pad_y)

    # === Additional Convenience Methods ===

    def composite(self, background: Any, foreground: Any) -> Any:
        """Alpha composite foreground over background."""
        if background.mode != "RGBA":
            background = background.convert("RGBA")
        if foreground.mode != "RGBA":
            foreground = foreground.convert("RGBA")
        return Image.alpha_composite(background, foreground)

    def crop(self, image: Any, box: tuple[int, int, int, int]) -> Any:
        """Crop image to specified box (left, top, right, bottom)."""
        return image.crop(box)

    def rotate(self, image: Any, angle: float, expand: bool = False) -> Any:
        """Rotate image by angle (degrees)."""
        return image.rotate(angle, expand=expand, resample=Image.Resampling.BILINEAR)

    def flip_horizontal(self, image: Any) -> Any:
        """Flip image horizontally."""
        return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    def flip_vertical(self, image: Any) -> Any:
        """Flip image vertically."""
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def adjust_opacity(self, image: Any, opacity: float) -> Any:
        """Adjust image opacity (0.0 to 1.0)."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")

        r, g, b, a = image.split()
        # Multiply alpha by opacity
        a = a.point(lambda x: int(x * opacity))
        return Image.merge("RGBA", (r, g, b, a))

    def apply_opacity(self, image: Any, opacity: float) -> Any:
        """Apply opacity to image alpha channel (alias for adjust_opacity)."""
        return self.adjust_opacity(image, opacity)

    def draw_ellipse_outline(
        self,
        image: Any,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> Any:
        """Draw ellipse outline on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.ellipse(bbox, outline=color, width=width)  # type: ignore[arg-type]
        return result

    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Pillow Image Processor",
            version="1.0.0",
            library_name="Pillow",
            library_version="N/A",
            capabilities=("image_processing", "resizing", "compositing", "alpha_blend"),
        )

    def health_check(self) -> bool:
        """Check if Pillow is available."""
        return HAS_PILLOW
