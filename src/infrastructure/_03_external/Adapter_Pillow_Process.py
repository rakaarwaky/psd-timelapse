"""
Module: Adapter_Pillow_Process.py

Tujuan:
    Implementasi inti pemrosesan gambar (versi orkestrasi dari ImageProcessingPort).

Masalah:
    Kebutuhan akan fungsionalitas pengolahan gambar tingkat lanjut seperti subpixel shift dan motion blur pada CPU.

Solusi:
    Implementasi AdapterPillowProcess yang menyediakan fitur pengolahan gambar lengkap dengan integrasi OpenCV jika tersedia.
"""
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from src.infrastructure._03_external.external_protocol import (
    AdapterInfo,
    AdapterMixin,
    ImageProcessingPort,
)

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False

try:
    import numpy as np

    HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore[assignment]
    HAS_NUMPY = False




class AdapterPillowProcess(ImageProcessingPort, AdapterMixin):
    """
    PIL/Pillow-based implementation of ImageProcessingPort.

    This is the default CPU-based image processing backend.
    For GPU acceleration, use CupyImageAdapter instead.
    """

    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow is required: pip install Pillow")

    def create_empty_image(
        self, width: int, height: int, color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0), mode: str = "RGBA"
    ) -> Image.Image:
        """Create a blank RGBA canvas."""
        return Image.new(mode, (width, height), color)

    def create_canvas(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Image.Image:
        """Deprecated: use create_empty_image."""
        return self.create_empty_image(width, height, color)

    def resize(
        self, image: Image.Image, size: tuple[int, int], resampling_method: str = "LANCZOS"
    ) -> Image.Image:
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
        target: Image.Image,
        source: Image.Image,
        position: tuple[int, int],
        use_alpha: bool = True,
    ) -> Image.Image:
        """Paste source onto target at position."""
        result = target.copy()
        if use_alpha and source.mode == "RGBA":
            result.paste(source, position, source)
        else:
            result.paste(source, position)
        return result

    def paste(
        self,
        target: Image.Image,
        source: Image.Image,
        position: tuple[int, int],
        mask: Image.Image | None = None,
    ) -> Image.Image:
        """Legacy paste for media port compat if needed."""
        result = target.copy()
        result.paste(source, position, mask)
        return result

    def apply_mask(self, image: Image.Image, mask: Image.Image) -> Image.Image:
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

    def gaussian_blur(self, image: Image.Image, radius: float) -> Image.Image:
        """Apply Gaussian blur to image."""
        return image.filter(ImageFilter.GaussianBlur(radius=radius))

    def draw_ellipse(
        self,
        image: Image.Image,
        bbox: tuple[float, float, float, float],
        fill: tuple[int, ...],
    ) -> Image.Image:
        """Draw filled ellipse on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.ellipse(bbox, fill=fill)  # type: ignore[arg-type]
        return result

    def draw_ellipse_outline(
        self,
        image: Image.Image,
        bbox: tuple[float, float, float, float],
        color: tuple[int, ...],
        width: int = 1,
    ) -> Image.Image:
        """Draw ellipse outline on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.ellipse(bbox, outline=color, width=width)  # type: ignore[arg-type]
        return result

    def draw_rectangle(
        self,
        image: Image.Image,
        top_left: tuple[int, int],
        bottom_right: tuple[int, int],
        color: tuple[int, int, int, int],
        outline: tuple[int, int, int, int] | None = None,
        width: int = 1,
    ) -> Image.Image:
        """Draw rectangle on image."""
        result = image.copy()
        draw = ImageDraw.Draw(result)
        draw.rectangle([top_left, bottom_right], fill=color, outline=outline, width=width)
        return result

    def get_size(self, image: Image.Image) -> tuple[int, int]:
        """Get image dimensions (width, height)."""
        return image.size

    def copy_image(self, image: Image.Image) -> Image.Image:
        """Create a copy of the image."""
        return image.copy()

    def copy(self, image: Image.Image) -> Image.Image:
        """Legacy copy."""
        return self.copy_image(image)

    def to_numpy(self, image: Image.Image) -> Any:
        """Convert PIL Image to numpy array."""
        if not HAS_NUMPY:
            raise ImportError("NumPy is required for to_numpy: pip install numpy")
        return np.array(image)

    def from_numpy(self, data: Any, mode: str = "RGBA") -> Image.Image:
        """Create PIL Image from numpy array."""
        return Image.fromarray(data, mode=mode)

    def split_channels(self, image: Image.Image) -> tuple[Image.Image, ...]:
        """Split image into individual channels."""
        return image.split()

    def merge_channels(
        self, channels: tuple[Image.Image, ...], mode: str = "RGBA"
    ) -> Image.Image:
        """Merge channels back into image."""
        return Image.merge(mode, channels)

    def blend_velocity_layer(
        self,
        buffer: Any,
        alpha_mask_image: Image.Image,
        position: tuple[int, int],
        velocity_vector: tuple[float, float, float]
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
        dest_slice[:] = (vel_pixel * alpha_broadcast) + (dest_slice * (1.0 - alpha_broadcast))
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

    def create_empty_image(
        self, width: int, height: int, color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0), mode: str = "RGBA"
    ) -> Any:
        """Create an empty image of specified dimensions, color, and mode."""
        return Image.new(mode, (width, height), color)
        
    def apply_opacity(self, image: Any, opacity: float) -> Any:
        """Apply opacity to image alpha channel."""
        return self.adjust_opacity(image, opacity)
        
    def paste_image(
        self, target: Any, source: Any, position: tuple[int, int], use_alpha: bool = True
    ) -> Any:
        """Paste source image onto target image."""
        result = target.copy()
        if use_alpha and source.mode == "RGBA":
            result.paste(source, position, source)
        else:
            result.paste(source, position)
        return result
        
    def convert_mode(self, image: Any, mode: str = "RGBA") -> Any:
        """Convert image to the specified color mode."""
        return image.convert(mode)

    def apply_motion_blur(self, image: Any, velocity: Any) -> tuple[Any, tuple[int, int]]:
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

    def composite(
        self, background: Image.Image, foreground: Image.Image
    ) -> Image.Image:
        """Alpha composite foreground over background."""
        if background.mode != "RGBA":
            background = background.convert("RGBA")
        if foreground.mode != "RGBA":
            foreground = foreground.convert("RGBA")
        return Image.alpha_composite(background, foreground)

    def crop(self, image: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
        """Crop image to specified box (left, top, right, bottom)."""
        return image.crop(box)

    def rotate(
        self, image: Image.Image, angle: float, expand: bool = False
    ) -> Image.Image:
        """Rotate image by angle (degrees)."""
        return image.rotate(angle, expand=expand, resample=Image.Resampling.BILINEAR)

    def flip_horizontal(self, image: Image.Image) -> Image.Image:
        """Flip image horizontally."""
        return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    def flip_vertical(self, image: Image.Image) -> Image.Image:
        """Flip image vertically."""
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    def adjust_opacity(self, image: Image.Image, opacity: float) -> Image.Image:
        """Adjust image opacity (0.0 to 1.0)."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")

        r, g, b, a = image.split()
        # Multiply alpha by opacity
        a = a.point(lambda x: int(x * opacity))
        return Image.merge("RGBA", (r, g, b, a))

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
