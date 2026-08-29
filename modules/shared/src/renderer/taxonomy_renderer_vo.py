"""Consolidated taxonomy value objects for the renderer domain."""

from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

import numpy as np
from PIL import Image

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    SceneLayer,
    lru_lookup,
    lru_store,
    rotation_xyz,
    scale,
    translation,
)
from modules.shared.src.renderer.taxonomy_renderer_constant import (
    RENDER_TEXTURE_CACHE_LIMIT,
)


class RenderBackendKind(StrEnum):
    """Resolved compute device class for one render session."""

    GPU = "gpu"
    CPU = "cpu"


@dataclass(frozen=True)
class RenderDeviceConfigVO:
    """Requested compute configuration for one render run."""

    width: int = 1080
    height: int = 1920
    prefer_gpu: bool = True

    def __post_init__(self) -> None:
        """Reject non-positive output dimensions."""
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Render device output dimensions must be positive")


@dataclass(frozen=True)
class RenderContextVO:
    """One bound graphics compute context descriptor."""

    backend: RenderBackendKind
    width: int
    height: int


@dataclass(frozen=True)
class RenderSessionVO:
    """Active render session state shared by rasterization passes."""

    context: RenderContextVO
    active: bool = True
    frames_rendered: int = 0


@dataclass(frozen=True)
class SurfaceHandleVO:
    """Identity of one cached texture surface managed by the surface manager."""

    key: str
    width: int
    height: int
    cached: bool = False

    def __post_init__(self) -> None:
        """Reject empty cache keys and non-positive surface sizes."""
        if not self.key.strip():
            raise ValueError("Surface handle key must not be empty")
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Surface handle dimensions must be positive")


@dataclass(frozen=True)
class FrameBufferBytesVO:
    """Raw RGBA readback bytes for one rasterized frame."""

    data: bytes
    width: int
    height: int
    frame_index: int

    def __post_init__(self) -> None:
        """Validate byte length against declared dimensions and frame index."""
        expected = self.width * self.height * 4
        if len(self.data) != expected:
            raise ValueError(
                "Frame buffer byte length must match width*height*4 RGBA bytes"
            )
        if self.frame_index < 0:
            raise ValueError("Frame buffer index must not be negative")


@dataclass(frozen=True)
class RenderResultVO:
    """Artifacts emitted by one completed renderer run."""

    video_path: Path
    total_frames: int
    fps: float


@dataclass(frozen=True)
class QualityPresetVO:
    """Named quality preset label for encoder selection."""

    value: str = "medium"

    def __post_init__(self) -> None:
        """Reject empty quality labels."""
        if not self.value.strip():
            raise ValueError("quality preset is required")


@dataclass(frozen=True)
class AspectRatio:
    """Video aspect ratio expressed as a width:height label."""

    value: str = "9:16"

    def __post_init__(self) -> None:
        """Reject empty aspect ratio labels."""
        if not self.value.strip():
            raise ValueError("aspect ratio is required")


@dataclass(frozen=True)
class EncodingConfig:
    """Configuration for video encoding."""

    codec: str = "libx264"
    crf: int = 18
    preset: str = "medium"
    pixel_format: str = "yuv420p"


@dataclass(frozen=True)
class RecordingParams:
    """Bundle of recording options an orchestrator passes to its encoder."""

    output_path: FilePath
    size: tuple[int, int]
    fps: float
    codec: str
    quality: str
    crf: int
    preset: str
    progress_callback: Callable[[dict[str, object]], None] | None = None
    target_frames: int | None = None
    aspect_ratio: AspectRatio | None = None
    config: EncodingConfig | None = None


# ── Shared texture-resolution helpers ────────────────────────────────────────
# AES forbids utility→utility imports, so pixel-resolution and matrix logic
# reused by the GPU/CPU rasterizer backends lives in taxonomy (importable by
# every layer).

_PATH_PIXEL_CACHE: OrderedDict[str, Image.Image] = OrderedDict()


def layer_model_matrix(
    layer: SceneLayer, width_px: int, height_px: int
) -> np.ndarray:
    """Build the translation @ rotation @ scale model matrix for one layer."""
    transform = layer.transform
    return (
        translation((transform.position.x, transform.position.y, transform.position.z))
        @ rotation_xyz(
            (transform.rotation.x, transform.rotation.y, transform.rotation.z)
        )
        @ scale(
            (
                width_px * transform.scale.x,
                height_px * transform.scale.y,
                transform.scale.z,
            )
        )
    )


def blank_texture() -> Image.Image:
    """Return the transparent 1x1 placeholder used for missing textures."""
    return Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def apply_mask_and_opacity(image: Image.Image, layer: SceneLayer) -> Image.Image:
    """Composite the layer mask into alpha, then scale alpha by opacity."""
    if layer.mask_texture_path is not None:
        mask = Image.open(Path(layer.mask_texture_path)).convert("L")
        if mask.size != image.size:
            mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        alpha = image.getchannel("A")
        merged = np.minimum(np.asarray(alpha), np.asarray(mask)).astype(np.uint8)
        image.putalpha(Image.fromarray(merged))
    if layer.opacity < 1.0:
        alpha_lut = [round(i * layer.opacity) for i in range(256)]
        image.putalpha(image.getchannel("A").point(alpha_lut))
    return image


def resolve_layer_pixels(layer: SceneLayer) -> Image.Image:
    """Resolve one layer into RGBA pixels with mask compositing and opacity.

    Inline image data wins over the texture path; path loads are LRU-cached.
    """
    inline = getattr(layer, "image_data", None)
    base: Image.Image | None = None
    if isinstance(inline, Image.Image):
        base = inline.convert("RGBA") if inline.mode != "RGBA" else inline.copy()
    elif layer.texture_path:
        cached = lru_lookup(_PATH_PIXEL_CACHE, layer.texture_path)
        if cached is not None:
            base = cached.copy()
        else:
            loaded = Image.open(Path(layer.texture_path)).convert("RGBA")
            lru_store(
                _PATH_PIXEL_CACHE,
                layer.texture_path,
                loaded,
                RENDER_TEXTURE_CACHE_LIMIT,
            )
            base = loaded.copy()
    if base is None:
        return blank_texture()
    return apply_mask_and_opacity(base, layer)


def surface_cache_key(layer: SceneLayer) -> str | None:
    """Build the dedupe key from embedded image data or the texture path."""
    if getattr(layer, "image_data", None) is not None:
        return f"{layer.layer_id}_{id(layer.image_data)}"
    if getattr(layer, "texture_path", None):
        return f"{layer.layer_id}_{layer.texture_path}"
    return None


__all__ = [
    "AspectRatio",
    "EncodingConfig",
    "FrameBufferBytesVO",
    "QualityPresetVO",
    "RecordingParams",
    "RenderBackendKind",
    "RenderContextVO",
    "RenderDeviceConfigVO",
    "RenderResultVO",
    "RenderSessionVO",
    "SurfaceHandleVO",
    "apply_mask_and_opacity",
    "blank_texture",
    "layer_model_matrix",
    "resolve_layer_pixels",
    "surface_cache_key",
]
