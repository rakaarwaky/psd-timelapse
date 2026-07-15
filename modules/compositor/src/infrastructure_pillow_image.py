"""
Purpose: Implementasi ImageProcessingPort untuk manipulasi gambar berbasis CPU.
"""

from dataclasses import dataclass, field
from typing import Any

from modules.shared.src.common.contract_adapter_port import ImageProcessingPort
from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_CURSOR_SIZE

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter

    HAS_PILLOW = True
except ImportError:
    HAS_PILLOW = False
    Image = None  # type: ignore[assignment]

try:
    import numpy as np

    HAS_NUMPY = True
except ImportError:
    np = None  # type: ignore[assignment]
    HAS_NUMPY = False


@dataclass(frozen=True)
class AdapterInfo:
    """Metadata describing an adapter."""
    name: str = ""
    version: str = ""
    library_name: str = ""
    library_version: str = ""
    capabilities: tuple[str, ...] = field(default_factory=tuple)


# ── Classification Summary ─────────────────────────────────────────────
# Adapter_Pillow_Image: 31 Public, 0 Helper, 6 Utility (blend_velocity_layer,
#   apply_subpixel_shift, convert_mode, adjust_opacity, apply_opacity + __init__)
# PillowCompositionAdapter: 5 Public
# Adapter_Pillow_Render: 4 Public, 1 Helper
# CpuBackendAdapter: 8 Public


class Adapter_Pillow_Image(ImageProcessingPort, AdapterMixin):
    """
    PIL/Pillow-based implementation of ImageProcessingPort.

    This is the default CPU-based image processing backend.
    For GPU acceleration, use CupyImageAdapter instead.
    """

    # [Helper]
    def __init__(self) -> None:
        if not HAS_PILLOW:
            raise ImportError("Pillow is required: pip install Pillow")

    # [Public]
    def open_image(self, path: str) -> Any:
        """Open an image from file path."""
        if not HAS_PILLOW:
            raise ImportError("Pillow is not installed.")
        return Image.open(path)

    # [Public]
    def save_image(self, image: Any, path: str) -> None:
        """Save an image to file path."""
        image.save(path)

    # [Public]
    def create_empty_image(
        self,
        width: int,
        height: int,
        color: tuple[int, int, int, int] | str | int = (0, 0, 0, 0),
        mode: str = "RGBA",
    ) -> Any:
        """Create a blank RGBA canvas."""
        return Image.new(mode, (width, height), color)

    # [Public]
    def create_canvas(
        self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)
    ) -> Any:
        """Deprecated: use create_empty_image."""
        return self.create_empty_image(width, height, color)

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
    def gaussian_blur(self, image: Any, radius: float) -> Any:
        """Apply Gaussian blur to image."""
        return image.filter(ImageFilter.GaussianBlur(radius=radius))

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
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

    # [Public]
    def get_size(self, image: Any) -> tuple[int, int]:
        """Get image dimensions (width, height)."""
        return image.size

    # [Public]
    def copy_image(self, image: Any) -> Any:
        """Create a copy of the image."""
        return image.copy()

    # [Public]
    def copy(self, image: Any) -> Any:
        """Legacy copy."""
        return self.copy_image(image)

    # [Public]
    def to_numpy(self, image: Any) -> Any:
        """Convert PIL Image to numpy array."""
        if not HAS_NUMPY:
            raise ImportError("NumPy is required for to_numpy: pip install numpy")
        return np.array(image)

    # [Public]
    def from_numpy(self, data: Any, mode: str = "RGBA") -> Any:
        """Create PIL Image from numpy array."""
        return Image.fromarray(data, mode=mode)

    # [Public]
    def split_channels(self, image: Any) -> tuple[Any, ...]:
        """Split image into individual channels."""
        return image.split()

    # [Public]
    def merge_channels(self, channels: tuple[Any, ...], mode: str = "RGBA") -> Any:
        """Merge channels back into image."""
        return Image.merge(mode, channels)

    # [Utility]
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

    # [Utility]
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

    # [Utility]
    def convert_mode(self, image: Any, mode: str = "RGBA") -> Any:
        """Convert image to the specified color mode."""
        return image.convert(mode)

    # [Public]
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

    # [Public]
    def composite(self, background: Any, foreground: Any) -> Any:
        """Alpha composite foreground over background."""
        if background.mode != "RGBA":
            background = background.convert("RGBA")
        if foreground.mode != "RGBA":
            foreground = foreground.convert("RGBA")
        return Image.alpha_composite(background, foreground)

    # [Public]
    def crop(self, image: Any, box: tuple[int, int, int, int]) -> Any:
        """Crop image to specified box (left, top, right, bottom)."""
        return image.crop(box)

    # [Public]
    def rotate(self, image: Any, angle: float, expand: bool = False) -> Any:
        """Rotate image by angle (degrees)."""
        return image.rotate(angle, expand=expand, resample=Image.Resampling.BILINEAR)

    # [Public]
    def flip_horizontal(self, image: Any) -> Any:
        """Flip image horizontally."""
        return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    # [Public]
    def flip_vertical(self, image: Any) -> Any:
        """Flip image vertically."""
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    # [Utility]
    def adjust_opacity(self, image: Any, opacity: float) -> Any:
        """Adjust image opacity (0.0 to 1.0)."""
        if image.mode != "RGBA":
            image = image.convert("RGBA")

        r, g, b, a = image.split()
        # Multiply alpha by opacity
        a = a.point(lambda x: int(x * opacity))
        return Image.merge("RGBA", (r, g, b, a))

    # [Utility]
    def apply_opacity(self, image: Any, opacity: float) -> Any:
        """Apply opacity to image alpha channel (alias for adjust_opacity)."""
        return self.adjust_opacity(image, opacity)

    # [Public]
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

    # [Public]
    def get_adapter_info(self) -> AdapterInfo:
        """Return metadata about this adapter."""
        return AdapterInfo(
            name="Pillow Image Processor",
            version="1.0.0",
            library_name="Pillow",
            library_version="N/A",
            capabilities=("image_processing", "resizing", "compositing", "alpha_blend"),
        )

    # [Public]
    def health_check(self) -> bool:
        """Check if Pillow is available."""
        return HAS_PILLOW


# ── LayerCompositorPort (merged from infrastructure_pillow_composition) ──

try:
    from src.infrastructure._03_external.external_protocol import LayerCompositorPort

    class PillowCompositionAdapter(Adapter_Pillow_Image, LayerCompositorPort):
        """Pillow-based LayerCompositorPort: alpha blending, opacity, layer compositing."""

        # [Public]
        def create_empty_mask(self, width: int, height: int) -> Any:
            return Image.new("L", (width, height), 0)

        # [Public]
        def alpha_composite(self, base: Image.Image, overlay: Image.Image) -> Image.Image:
            if base.mode != "RGBA":
                base = base.convert("RGBA")
            if overlay.mode != "RGBA":
                overlay = overlay.convert("RGBA")
            return Image.alpha_composite(base, overlay)

        # [Public]
        def render_layer_to_image(
            self, layer_img: Any, layer: Any, state: Any,
            canvas_width: int, canvas_height: int, cumulative_masks: dict[str, Any],
        ) -> Any:
            output = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
            if not getattr(state, "visible", True):
                return output
            if layer_img is None:
                return output
            if not isinstance(layer_img, Image.Image):
                return output
            if layer_img.mode != "RGBA":
                layer_img = layer_img.convert("RGBA")
            opacity = getattr(state, "opacity", 1.0)
            if opacity < 1.0:
                r, g, b, a = layer_img.split()
                a = a.point(lambda x: int(x * opacity))
                layer_img = Image.merge("RGBA", (r, g, b, a))
            offset_x = getattr(state, "offset_x", 0)
            offset_y = getattr(state, "offset_y", 0)
            output.paste(layer_img, (offset_x, offset_y), layer_img)
            return output

        # [Public]
        def composite_layers(self, layers: list, canvas_width: int, canvas_height: int, blend_mode: str = "normal") -> Any:
            output = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
            for layer_img in layers:
                if layer_img and isinstance(layer_img, Image.Image):
                    if layer_img.mode != "RGBA":
                        layer_img = layer_img.convert("RGBA")
                    output = Image.alpha_composite(output, layer_img)
            return output

        # [Public]
        def apply_blend_mode(self, base: Any, overlay: Any, blend_mode: str, opacity: float = 1.0) -> Any:
            if not isinstance(base, Image.Image) or not isinstance(overlay, Image.Image):
                return base
            if base.mode != "RGBA":
                base = base.convert("RGBA")
            if overlay.mode != "RGBA":
                overlay = overlay.convert("RGBA")
            if opacity < 1.0:
                r, g, b, a = overlay.split()
                a = a.point(lambda x: int(x * opacity))
                overlay = Image.merge("RGBA", (r, g, b, a))
            return Image.alpha_composite(base, overlay)

except ImportError:
    pass


# ── RendererPort (merged from infrastructure_pillow_render) ──────────

try:
    from src.infrastructure._03_external.external_protocol import RendererPort

    class Adapter_Pillow_Render(RendererPort):
        """Pillow-based RendererPort: frame rendering, layer compositing, cursor drawing."""

        # [Helper]
        def __init__(self) -> None:
            if not HAS_PILLOW:
                raise ImportError("Pillow not installed. Run: pip install Pillow")

        # [Public]
        def render_frame(self, world: Any, camera: Any, viewport: Any) -> Any:
            frame = Image.new("RGBA", (viewport.output_width, viewport.output_height), getattr(viewport, "background_color", (0, 0, 0, 0)))
            for layer in world.scene.calculate_iterate_visible():
                frame = self.composite_layer(frame, layer, camera, viewport)
            return frame

        # [Public]
        def composite_layer(self, base_image: Any, layer: Any, camera: Any, viewport: Any, opacity_override: float | None = None) -> Any:
            if layer.image_data is None or not isinstance(layer.image_data, Image.Image):
                return base_image
            layer_img = layer.image_data
            new_width = int(getattr(layer.bounds, "width", 0))
            new_height = int(getattr(layer.bounds, "height", 0))
            if new_width <= 0 or new_height <= 0:
                return base_image
            try:
                scaled = layer_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
            except Exception:
                return base_image
            opacity = opacity_override if opacity_override is not None else getattr(layer, "opacity", 1.0)
            if opacity < 1.0:
                r, g, b, a = scaled.split()
                a = a.point(lambda x: int(x * opacity))
                scaled = Image.merge("RGBA", (r, g, b, a))
            try:
                if scaled.mode == "RGBA":
                    base_image.paste(scaled, (int(getattr(layer.bounds, "x", 0)), int(getattr(layer.bounds, "y", 0))), scaled)
                else:
                    base_image.paste(scaled, (int(getattr(layer.bounds, "x", 0)), int(getattr(layer.bounds, "y", 0))))
            except Exception:
                pass
            return base_image

        # [Public]
        def create_blank_frame(self, viewport: Any) -> Any:
            return Image.new("RGBA", (viewport.output_width, viewport.output_height), getattr(viewport, "background_color", (0, 0, 0, 0)))

        # [Public]
        def save_frame(self, image: Any, file_path: str, format: str = "PNG") -> None:
            image.save(file_path, format=format)

        # [Public]
        def draw_cursor(self, frame: Any, position: Any, size: int = DEFAULT_CURSOR_SIZE, color: tuple = (0, 0, 0, 200)) -> Any:
            draw = ImageDraw.Draw(frame)
            x, y = int(position.x), int(position.y)
            points = [(x, y), (x, y + size), (x + size * 0.3, y + size * 0.7), (x + size * 0.5, y + size * 0.7), (x + size * 0.7, y + size), (x + size * 0.5, y + size * 0.5), (x + size, y + size * 0.5)]
            draw.polygon(points, fill=color)
            return frame

except ImportError:
    pass


# ── CompositingBackend (merged from infrastructure_pillow_backend) ───

from modules.shared.src.compositor.contract_compositing_backend_port import (
    CompositingBackend,
)


class CpuBackendAdapter(CompositingBackend):
    """Pillow-based CompositingBackend: resize, paste, alpha composite."""

    # [Public]
    def copy(self, image: Any) -> Any:
        return image.copy() if hasattr(image, "copy") else image

    # [Public]
    def resize(self, image: Any, size: tuple[int, int]) -> Any:
        return image.resize(size, Image.Resampling.LANCZOS) if isinstance(image, Image.Image) else image

    # [Public]
    def paste(self, target: Any, source: Any, pos: tuple[int, int]) -> None:
        if isinstance(target, Image.Image) and isinstance(source, Image.Image):
            target.paste(source, pos, source if source.mode == "RGBA" else None)

    # [Public]
    def get_size(self, image: Any) -> tuple[int, int]:
        if isinstance(image, Image.Image):
            return image.size
        if hasattr(image, "shape"):
            return image.shape[1], image.shape[0]
        return (0, 0)

    # [Public]
    def is_rgba(self, image: Any) -> bool:
        return isinstance(image, Image.Image) and image.mode == "RGBA"

    # [Public]
    def create_blank(self, width: int, height: int, color: tuple[int, int, int, int] = (0, 0, 0, 0)) -> Any:
        return Image.new("RGBA", (width, height), color)

    # [Public]
    def alpha_composite(self, base: Any, overlay: Any) -> Any:
        if not isinstance(base, Image.Image):
            return overlay
        if not isinstance(overlay, Image.Image):
            return base
        if base.mode != "RGBA":
            base = base.convert("RGBA")
        if overlay.mode != "RGBA":
            overlay = overlay.convert("RGBA")
        return Image.alpha_composite(base, overlay)

    # [Public]
    def to_device(self, image: Any) -> Any:
        if isinstance(image, Image.Image):
            return image
        try:
            import numpy as np
            if isinstance(image, np.ndarray):
                return Image.fromarray(image)
        except ImportError:
            pass
        return image
