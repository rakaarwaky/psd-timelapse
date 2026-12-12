"""Consolidated taxonomy value objects for the renderer domain."""

import hashlib
import logging
import os
import weakref
from collections import OrderedDict
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from enum import Enum, StrEnum
from pathlib import Path
from typing import Any, Final, Protocol, runtime_checkable

import numpy as np
from PIL import Image

from modules.compositor.src.taxonomy_compositor_cache_vo import (
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    TEXTURE_STORE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneLayer,
)
from modules.renderer.src.taxonomy_renderer_constant import (
    RENDER_TEXTURE_CACHE_LIMIT,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME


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


@runtime_checkable
class SurfaceImageResolver(Protocol):
    """Structural view of the one surface-manager method the rasterizers use.

    The utility rasterizers accept any object that can resolve a layer to its
    RGBA pixels (the shared pixel cache). They must stay free of contract-layer
    dependencies, so this taxonomy protocol — not ``ISurfaceManagerProtocol`` —
    is the annotation; ``CapabilitiesSurfaceManager`` satisfies it structurally.
    The returned image is READ-ONLY for every caller: it may be the shared
    cache instance.
    """

    def resolve_layer_image(self, layer: SceneLayer) -> Image.Image: ...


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
    png_sequence: bool = False


# ── AES402 single-entry-point envelopes ──────────────────────────────────────


class RendererOperationVO(str, Enum):
    """Request verbs the Renderer aggregate dispatches on."""

    RENDER_VIDEO = "render_video"
    SET_PROGRESS_CALLBACK = "set_progress_callback"
    CANCEL = "cancel"
    GET_ACTIVE = "get_active"


@dataclass(frozen=True)
class RendererRequestVO:
    """One requested Renderer verb and its operands."""

    operation: RendererOperationVO = RendererOperationVO.RENDER_VIDEO
    frames: Iterator[object] | None = None
    total_frames: int = 0
    fps: float = 30.0
    output_path: Path | None = None
    config: object | None = None
    progress_callback: object | None = None


@dataclass(frozen=True)
class RendererResponseVO:
    """Envelope wrapping the concrete value each Renderer verb returns."""

    operation: RendererOperationVO
    result: RenderResultVO | None = None
    active: bool = False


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
    png_sequence: bool = False


@dataclass(frozen=True)
class UICompositeSpec:
    """Two-texture UI shell composite: shell base + rows strip.

    The rows strip is a small opaque band that is composited onto the shell
    base at ``rows_offset`` (top-left pixel) in the GPU FBO pass, replacing
    the per-frame CPU ``shell.copy()`` + ``alpha_composite(rows)`` step.
    ``shell_image`` is the frame-invariant static chrome; ``rows_image``
    is the per-frame (or per-panel-state) rows band.
    """

    shell_image: object
    rows_image: object | None = None
    rows_offset: tuple[int, int] = (0, 0)


@dataclass(frozen=True)
class InteractionSpriteVO:
    """Two small interaction sprites: cursor arrow + brush ring.

    Replaces the full-canvas transparent overlay that was allocated, drawn
    with ``ImageDraw``, PNG-encoded, and uploaded as a texture every frame.
    Each sprite is a small opaque image (cursor: 96×96; brush ring:
    variable) positioned in output-frame pixel coordinates.  The GPU
    rasterizer draws them as two small quads at the projected position;
    the CPU software rasterizer composites them onto the canvas in memory.
    """

    cursor_image: object | None = None
    cursor_position: tuple[float, float] = (0.0, 0.0)
    brush_image: object | None = None
    brush_position: tuple[float, float] = (0.0, 0.0)
    brush_radius: float = 0.0


@dataclass
class EglPipelineState:
    """Typed container for process-global EGL/GL pipeline state.

    Declared in taxonomy because utility files may not define types (AES404);
    the instance itself lives in the GPU rasterizer that mutates it. Unlike the
    frozen value objects above this one is mutable by design: it is the single
    process-global EGL/GL handle set that the rasterizer rebinds in place.
    """

    display: Any = None
    context: Any = None
    surface: Any = None
    program: Any = None
    vao: Any = None
    vbo: Any = None
    ebo: Any = None
    size: tuple[int, int] = (0, 0)
    initialized: bool = False
    bound_thread_id: int | None = None
    bound_pid: int = field(default_factory=os.getpid)


# ── Shared texture-resolution & matrix helpers ──────────────────────────────
def normalize(vector: np.ndarray) -> np.ndarray:
    """Return a unit vector for *vector*, raising on near-zero length."""
    length = float(np.linalg.norm(vector))
    if length <= 1e-9:
        raise ValueError("Camera vector must not have zero length")
    return vector / length


def look_at(camera: CameraState) -> np.ndarray:
    """Build a 4x4 view matrix placing the camera at *camera*."""
    position = np.array(
        [camera.position.x, camera.position.y, camera.position.z], dtype=np.float32
    )
    target = np.array(
        [camera.target.x, camera.target.y, camera.target.z], dtype=np.float32
    )
    up = np.array([camera.up.x, camera.up.y, camera.up.z], dtype=np.float32)
    forward = normalize(target - position)
    right = normalize(np.cross(forward, up))
    corrected_up = np.cross(right, forward)
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, :3] = right
    matrix[1, :3] = corrected_up
    matrix[2, :3] = -forward
    matrix[:3, 3] = -matrix[:3, :3] @ position
    return matrix


def perspective(camera: CameraState, output_size: tuple[int, int]) -> np.ndarray:
    """Build a 4x4 perspective projection matrix for *camera* and *output_size*."""
    width, height = output_size
    aspect = width / height
    field_of_view = 2.0 * np.arctan(36.0 / (2.0 * camera.focal_length))
    focal = 1.0 / np.tan(field_of_view / 2.0)
    near = camera.near_clip
    far = camera.far_clip
    matrix = np.zeros((4, 4), dtype=np.float32)
    matrix[0, 0] = focal / aspect
    matrix[1, 1] = focal
    matrix[2, 2] = (far + near) / (near - far)
    matrix[2, 3] = (2.0 * far * near) / (near - far)
    matrix[3, 2] = -1.0
    return matrix


def translation(position: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 translation matrix from *position*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[:3, 3] = np.array(position, dtype=np.float32)
    return matrix


def scale(scale_vec: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 non-uniform scale matrix from *scale_vec*."""
    matrix = np.eye(4, dtype=np.float32)
    matrix[0, 0], matrix[1, 1], matrix[2, 2] = scale_vec
    return matrix


def rotation_xyz(rotation: tuple[float, float, float]) -> np.ndarray:
    """Build a 4x4 rotation matrix from Euler angles *rotation* (degrees, XYZ order)."""
    rx, ry, rz = np.deg2rad(rotation)
    x_matrix = np.array(
        [
            [1, 0, 0, 0],
            [0, np.cos(rx), -np.sin(rx), 0],
            [0, np.sin(rx), np.cos(rx), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    y_matrix = np.array(
        [
            [np.cos(ry), 0, np.sin(ry), 0],
            [0, 1, 0, 0],
            [-np.sin(ry), 0, np.cos(ry), 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    z_matrix = np.array(
        [
            [np.cos(rz), -np.sin(rz), 0, 0],
            [np.sin(rz), np.cos(rz), 0, 0],
            [0, 0, 1, 0],
            [0, 0, 0, 1],
        ],
        dtype=np.float32,
    )
    return z_matrix @ y_matrix @ x_matrix


_PATH_PIXEL_CACHE: OrderedDict[str, Image.Image] = OrderedDict()
# Every value here is one decoded RGBA plane - the same payload the compositor's
# texture store holds - so it reuses that store's byte ceiling
# (TEXTURE_STORE_MAX_BYTES) instead of inventing a second number for one kind of
# raster. Hot-path traffic resolves through CapabilitiesSurfaceManager's own
# cache and leaves this one empty, so the bound covers a caller that goes
# straight to resolve_layer_pixels.


def layer_model_matrix(layer: SceneLayer, width_px: int, height_px: int) -> np.ndarray:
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


# The blank placeholder is one shared READ-ONLY instance so degradation is
# recognizable by identity: the surface manager withholds it from the pixel
# cache and the GPU rasterizer keeps it out of the texture cache, letting a
# transiently unreadable texture heal on a later frame.
BLANK_TEXTURE: Final[Image.Image] = Image.new("RGBA", (1, 1), (0, 0, 0, 0))


def blank_texture() -> Image.Image:
    """Return the transparent 1x1 placeholder used for missing textures."""
    return BLANK_TEXTURE


# Mask-degradation warning dedup. A broken sidecar (missing or corrupt) is
# re-resolved by both rasterizers on every frame, so without dedup a 300-frame
# render would emit 300 identical WARNING lines for one root cause. Each
# distinct (kind, path) pair logs exactly once for the process lifetime: the
# set only ever grows, so a second call for the same broken sidecar adds no
# information and is suppressed — once a path has been reported, the render
# keeps degrading to "no mask" in silence, which is the intended behavior.
# A missing and a corrupt sidecar are keyed separately so a corrupt file is
# not silently swallowed by a missing-file entry (or vice versa).
_MASK_DEGRADATION_WARNED: set[str] = set()


def _warn_mask_degradation(kind: str, mask_path: Path, layer_id: str) -> None:
    """Emit one deduped graceful-degradation warning for a broken mask sidecar.

    ``kind`` is ``"missing"`` or ``"corrupt"``; the warning fires only the
    first time a given ``(kind, path)`` pair is seen, so repeated per-frame
    calls for the same broken sidecar do not flood the log.
    """
    key = f"{kind}|{mask_path}"
    if key in _MASK_DEGRADATION_WARNED:
        return
    _MASK_DEGRADATION_WARNED.add(key)
    if kind == "missing":
        message = "Mask texture %s missing for layer %s; rendering without mask"
    else:
        message = "Mask texture %s unreadable for layer %s; rendering without mask"
    logging.getLogger(LOGGER_NAME).warning(message, mask_path, layer_id)


def apply_mask_and_opacity(image: Image.Image, layer: SceneLayer) -> Image.Image:
    """Composite the layer mask into alpha, then scale alpha by opacity."""
    if layer.mask_texture_path:
        mask_path = Path(layer.mask_texture_path)
        if not mask_path.is_file():
            # A dangling marker must degrade to "no mask" rather than crash the
            # frame: the sidecar may be missing when the manifest predates the
            # rasterizer that writes it, or the run directory was pruned.
            _warn_mask_degradation("missing", mask_path, layer.layer_id)
        else:
            try:
                mask = Image.open(mask_path).convert("L")
            except OSError:
                # A sidecar that passes is_file() but fails to decode (truncated,
                # zero-byte, or non-image bytes) must degrade to "no mask" just
                # like the missing-file case. PIL raises UnidentifiedImageError
                # (a subclass of OSError) for unrecognizable bytes and a plain
                # OSError for a signature that parses but truncates mid-stream,
                # so catching OSError covers both.
                _warn_mask_degradation("corrupt", mask_path, layer.layer_id)
            else:
                if mask.size != image.size:
                    mask = mask.resize(image.size, Image.Resampling.LANCZOS)
                alpha = image.getchannel("A")
                merged = np.minimum(np.asarray(alpha), np.asarray(mask)).astype(
                    np.uint8
                )
                image.putalpha(Image.fromarray(merged))
    if layer.opacity < 1.0:
        alpha_lut = [round(i * layer.opacity) for i in range(256)]
        image.putalpha(image.getchannel("A").point(alpha_lut))
    return image


def resolve_layer_pixels(layer: SceneLayer) -> Image.Image:
    """Resolve one layer into RGBA pixels with mask compositing and opacity.

    Inline image data wins over the texture path; path loads are LRU-cached
    inside ``_PATH_PIXEL_CACHE``, which is bounded by ``TEXTURE_STORE_MAX_BYTES``
    as well as by ``RENDER_TEXTURE_CACHE_LIMIT``.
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
            lru_store_bounded(
                _PATH_PIXEL_CACHE,
                layer.texture_path,
                loaded,
                RENDER_TEXTURE_CACHE_LIMIT,
                TEXTURE_STORE_MAX_BYTES,
                raster_bytes,
            )
            base = loaded.copy()
    if base is None:
        return blank_texture()
    return apply_mask_and_opacity(base, layer)


_DIGEST_ATTR = "_psd_tl_pixel_digest"
# Bounded in-frame digest memo. An image is rebound ~46 times per frame and
# hashing its pixels each time was 57% of render wall-clock, so the digest is
# computed once and reused; entries are dropped at every frame boundary via
# invalidate_digest_cache so a later in-place edit is never read stale.
# WeakValue: tracking itself must not keep a per-frame image alive — an image
# that is already gone simply has no live entry to clear.
_TRACKED_DIGEST_IMAGES: weakref.WeakValueDictionary = weakref.WeakValueDictionary()


def _memoised_digest(image: Image.Image) -> str:
    """Return the content digest of *image*, computing it at most once.

    ``image.tobytes()`` plus a blake2b over it costs ~7.5 ms per 8MP image, and
    one image is rebound ~46 times across the frames sharing its layer state —
    hashing on every bind made that 57% of render wall-clock. The digest is
    stashed on the image object and in a weak dict of the live objects, so a
    freed image contributes no lingering entry. ``invalidate_digest_cache``
    drops the memo at the frame boundary; an in-place edit between frames is
    therefore never served a stale-content key.
    """
    cached = getattr(image, _DIGEST_ATTR, None)
    if cached is not None:
        return cached
    digest = hashlib.blake2b(
        image.tobytes(),
        digest_size=16,
        key=f"{image.mode}|{image.width}x{image.height}".encode(),
    ).hexdigest()
    try:
        setattr(image, _DIGEST_ATTR, digest)
    except (AttributeError, TypeError):
        pass
    _TRACKED_DIGEST_IMAGES[id(image)] = image
    return digest


def invalidate_digest_cache() -> None:
    """Drop every memoised pixel digest at a frame boundary.

    The compositor builds a fresh ``SceneLayer`` image set per frame; clearing
    the per-image digests there keeps the memo bounded to one frame and makes
    an in-place pixel edit visible on the next bind instead of pinning a
    stale-content surface. Only live images remain in the weak dict, so an
    image that already went out of scope at the previous boundary has nothing
    left to clear.
    """
    for image in list(_TRACKED_DIGEST_IMAGES.values()):
        try:
            delattr(image, _DIGEST_ATTR)
        except (AttributeError, TypeError):
            pass
    _TRACKED_DIGEST_IMAGES.clear()


def surface_cache_key(layer: SceneLayer) -> str | None:
    """Build the canonical dedupe key for one layer's cached pixels.

    The source term mirrors ``resolve_layer_pixels``: an inline PIL image is
    keyed by a digest of its pixels, anything else inline is ignored and the
    texture path keys by name. Opacity and mask path are part of the key
    because both are baked into the resolved pixels: two layers sharing a
    texture but differing in either must never read each other's cached
    surface.

    The digest itself is memoised per image object (``_memoised_digest``):
    hashing up to 8MB of pixels per bind made this call ~57% of render
    wall-clock on the 441-frame fixture, and one image is rebound ~46 times
    across the frames that share its layer state.
    """
    inline = getattr(layer, "image_data", None)
    if isinstance(inline, Image.Image):
        source = f"sha:{_memoised_digest(inline)}"
    elif layer.texture_path:
        source = f"path:{layer.texture_path}"
    else:
        return None
    mask = layer.mask_texture_path or "-"
    return f"{layer.layer_id}|{source}|{float(layer.opacity)}|{mask}"


def lerp_model_matrix(a: np.ndarray, b: np.ndarray, t: float) -> np.ndarray:
    """Element-wise lerp of two 4×4 model matrices for one layer.

    Valid because the model matrix is a product of translation, rotation,
    and scale; for the small angular deltas between adjacent shutter
    sub-samples the element-wise blend is a close approximation and is
    what the GPU vertex shader would produce anyway.
    """
    return (a * (1.0 - t) + b * t).astype(np.float32)


__all__ = [
    "BLANK_TEXTURE",
    "AspectRatio",
    "EncodingConfig",
    "FrameBufferBytesVO",
    "InteractionSpriteVO",
    "QualityPresetVO",
    "RecordingParams",
    "RenderBackendKind",
    "RenderContextVO",
    "RenderDeviceConfigVO",
    "RenderResultVO",
    "RenderSessionVO",
    "RendererOperationVO",
    "RendererRequestVO",
    "RendererResponseVO",
    "SurfaceHandleVO",
    "UICompositeSpec",
    "apply_mask_and_opacity",
    "blank_texture",
    "layer_model_matrix",
    "lerp_model_matrix",
    "resolve_layer_pixels",
    "surface_cache_key",
]
