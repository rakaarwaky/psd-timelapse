"""Photoshop UI capability: owns the shell rasters, delegates all drawing.

The utilities it calls are stateless, so every cache that outlives one frame is
held here and passed in. One instance exists per compositor container, which is
what keeps two containers in one process from evicting - or being served by -
each other's frames.
"""

import functools
import logging
from collections import OrderedDict
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image, ImageFont

from modules.compositor.src.contract_compositor_protocol import (
    IPhotoshopUIProtocol,
)
from modules.compositor.src.taxonomy_compositor_cache_vo import (
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    DYNAMIC_SHELL_CACHE_LIMIT,
    DYNAMIC_SHELL_CACHE_MAX_BYTES,
    ICON_FALLBACK_CACHE_LIMIT,
    ICON_FALLBACK_CACHE_MAX_BYTES,
    REFERENCE_SIZE,
    STATIC_SHELL_CACHE_LIMIT,
    STATIC_SHELL_CACHE_MAX_BYTES,
    TYPE_SCALE,
    VIEWPORT_TRANSPARENT,
)
from modules.compositor.src.taxonomy_compositor_constant import (
    PHOTOSHOP_UI_PALETTE as PALETTE,
)
from modules.compositor.src.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)
from modules.compositor.src.utility_photoshop_chrome import paint_static_shell
from modules.compositor.src.utility_photoshop_geometry import (
    PhotoshopShellLayout,
    shell_layout,
)
from modules.compositor.src.utility_photoshop_layers import (
    LayerThumbnailCache,
    active_layer_id,
    held_ui_manifest,
    panel_content_stamp,
    render_layers_rows,
    visibility_states,
)
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME

# One fully painted shell per output size; the value is a whole RGBA frame.
StaticShellCache = OrderedDict[tuple[int, int], Image.Image]
# One Layers rows strip per panel state, keyed by everything the rows read.
# The panel content stamp mixes (id, name) pairs with the source-image
# identities the rows composite, so a second document that shares the first's
# ids, names and visibility still keys separately (review/3 BE-006).
LayerRowsKey = tuple[
    tuple[int, int],
    str | None,
    tuple[bool, ...],
    tuple[tuple[str, str] | int, ...],
]
LayerRowsCache = OrderedDict[LayerRowsKey, Image.Image]

#: App logger held by the stdlib manager: a capability may import nothing above
#: Taxonomy, so it writes through the one logger the app logging capability
#: configures (ARCHITECTURE.md § 12).
_LOGGER = logging.getLogger(LOGGER_NAME)

# Neutral fallback for optional decorative assets (FRD FR-002 edge case), cached
# per size so a permanently missing icon costs one dict lookup per frame instead
# of the filesystem re-hit and re-raise the old code produced (V-1, C-4). The
# owner is the capability that renders the frames: a placeholder is a raster and
# its size follows the output resolution, so both budgets are enforced on insert.
IconFallbackCache = OrderedDict[tuple[int, int], Image.Image]


def _asset_path(*parts: str) -> Path:
    # The asset root is the workspace root, three levels up from this file:
    # src/ -> shared/ -> modules/.
    return Path(__file__).resolve().parents[3] / "assets" / Path(*parts)


@functools.lru_cache(maxsize=64)
def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Return the shell face at one pixel size.

    The cache key is the size and nothing else. A ``bold`` flag used to ride
    along in that key and be discarded in the body, so ``bold=True`` and
    ``bold=False`` allocated two entries for one font (A-4/P-3). InterVariable
    is a variable font with no separate bold file in ``assets/fonts`` and no
    caller asked for a second weight, so the dead dimension is removed rather
    than half-implemented.
    """
    path = _asset_path("fonts", "InterVariable.ttf")
    if path.is_file():
        return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def scaled_font(
    token: str, output_width: int
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Return the shell font for one ``TYPE_SCALE`` token at an output width (V-2)."""
    try:
        typeface = TYPE_SCALE[token]
    except KeyError as exc:
        raise ValueError(f"unknown typography token: {token}") from exc
    reference_px = typeface.reference_px * output_width / REFERENCE_SIZE[0]
    return _font(max(typeface.min_px, round(reference_px)))


def _transparent_fallback(
    cache: IconFallbackCache, size: tuple[int, int]
) -> Image.Image:
    """Return the cached fully transparent placeholder of one size."""
    cached = lru_lookup(cache, size)
    if cached is None:
        cached = Image.new("RGBA", size, VIEWPORT_TRANSPARENT)
        lru_store_bounded(
            cache,
            size,
            cached,
            ICON_FALLBACK_CACHE_LIMIT,
            ICON_FALLBACK_CACHE_MAX_BYTES,
            raster_bytes,
        )
    return cached


@functools.lru_cache(maxsize=128)
def _load_icon(category: str, name: str, size: tuple[int, int]) -> Image.Image | None:
    """Load one optional decorative UI icon, or report it as absent.

    FRD FR-002 requires a missing optional decorative asset to degrade to the
    documented neutral fallback without changing viewport geometry. Every icon
    the shell draws is decorative: header, toolbars, Layers panel and viewport
    frame are built from rectangles and lines, so no single PNG can make a frame
    unrenderable. ``PhotoshopUiAssetError`` stays reserved for assets the shell
    cannot be redrawn without, which is structural (``_load_structural_asset``).

    The memo is a ``functools.lru_cache``, not a caller-owned cache, on purpose:
    its key is the asset path plus the requested edge, so an entry is
    content-addressed and cannot serve one file's pixels for another (unlike the
    ``id()``-keyed caches), and its ceiling is set by the icon grid - 128 icons
    at the certified 28 px edge are 401,408 B - not by the document, so it holds
    no per-session raster state for the capability to own. A missing file is
    memoised as ``None``, which is also what keeps the warning below to one line
    per absent asset instead of one per frame.
    """
    path = _asset_path("ui_icons", category, name)
    if not path.is_file():
        _LOGGER.warning("Photoshop UI icon missing, neutral fallback in use: %s", path)
        return None
    return Image.open(path).convert("RGBA").resize(size, Image.Resampling.BILINEAR)


def load_ui_icon(
    fallback_cache: IconFallbackCache, category: str, name: str, size: tuple[int, int]
) -> Image.Image:
    """Return one decorative icon, or the shared transparent placeholder."""
    icon = _load_icon(category, name, size)
    if icon is None:
        return _transparent_fallback(fallback_cache, size)
    return icon


def _load_structural_asset(path: Path, role: str) -> Image.Image:
    """Load an asset the shell cannot substitute a placeholder for (FR-002)."""
    if not path.is_file():
        raise PhotoshopUiAssetError(f"Photoshop {role} asset is missing: {path}")
    return Image.open(path).convert("RGBA")


def header_logo(logo_box: int) -> Image.Image:
    """Return the framed Ps logo sized to the header's left edge.

    The logo is the one asset with no neutral substitute, so this raises when
    the file is absent; the caller composites the returned block and never
    mutates it.
    """
    logo = _load_structural_asset(
        _asset_path("ui_icons", "header", "Ps_logo.png"), "logo"
    )
    logo.thumbnail((logo_box - 10, logo_box - 10), Image.Resampling.LANCZOS)
    logo_frame = Image.new("RGBA", (logo_box, logo_box), PALETTE.brand_block)
    logo_frame.alpha_composite(
        logo, dest=((logo_box - logo.width) // 2, (logo_box - logo.height) // 2)
    )
    return logo_frame


# ─── Block 1: Module Declaration ───
class CapabilitiesPhotoshopUI(IPhotoshopUIProtocol):
    """Implement the Photoshop UI protocol through stateless utilities."""

    def __init__(self) -> None:
        # Every value below is a decoded raster sized by the output resolution,
        # so each cache is bounded twice over - entry count and retained bytes -
        # and belongs to this instance rather than to the process.
        self._static_shell_cache: StaticShellCache = OrderedDict()
        self._layer_rows_cache: LayerRowsCache = OrderedDict()
        self._thumbnail_cache: LayerThumbnailCache = OrderedDict()
        self._icon_fallback_cache: IconFallbackCache = OrderedDict()

    # ─── Block 2: Module Contract ───
    def generate_photoshop_ui(
        self,
        layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        frame_index: int,
        output_size: tuple[int, int],
        document_rect: CanvasRect,
        total_frames: int,
    ) -> tuple[Image.Image, Image.Image]:
        """Render one transparent Photoshop shell frame.

        Returns ``(shell, rows)`` where ``shell`` is the frame-invariant static
        chrome (header, toolbars, tabs, footer) and ``rows`` is the per-frame
        (or per-panel-state) Layers rows band positioned at
        ``rows_region[1]``.  The caller composites them: the GPU rasterizer
        uses a single FBO blit + quad draw; the CPU software rasterizer uses
        ``shell.copy()`` + ``alpha_composite(rows)`` as before.
        """
        # Step 1: Resolve the output-space geometry once, then reuse it for both
        # the cached chrome and the cached rows band.
        del document_rect
        layout = shell_layout(output_size)
        shell = self._static_shell_base(output_size, layout)
        rows = self._layer_rows_strip(
            layers, layer_images, frame_index, output_size, layout, total_frames
        )
        return shell, rows

    # ─── Block 3: Module Helpers ───
    def _static_shell_base(
        self, output_size: tuple[int, int], layout: PhotoshopShellLayout
    ) -> Image.Image:
        """Return the frame-invariant shell for one size as a fresh copy.

        The header, both toolbars, the tab strip, the controls row and the
        footer depend on nothing but the output size, so they are built once per
        size and every frame composites its rows onto a copy of that base (P-2).
        """
        cache_key = (output_size[0], output_size[1])
        cached = lru_lookup(self._static_shell_cache, cache_key)
        if cached is not None:
            return cached.copy()

        shell = paint_static_shell(
            output_size,
            layout,
            scaled_font("display", output_size[0]),
            scaled_font("body", output_size[0]),
            scaled_font("caption", output_size[0]),
            header_logo,
            self._load_icon,
        )
        lru_store_bounded(
            self._static_shell_cache,
            cache_key,
            shell,
            STATIC_SHELL_CACHE_LIMIT,
            STATIC_SHELL_CACHE_MAX_BYTES,
            raster_bytes,
        )
        return shell.copy()

    def _layer_rows_strip(
        self,
        layers: Sequence[Mapping[str, object]],
        layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
        frame_index: int,
        output_size: tuple[int, int],
        layout: PhotoshopShellLayout,
        total_frames: int,
    ) -> Image.Image:
        """Return the rows band for one panel state, rebuilding only on a miss."""
        active_id = active_layer_id(layers, frame_index)
        vis_states = visibility_states(layers, frame_index, total_frames)
        cache_key: LayerRowsKey = (
            output_size,
            active_id,
            vis_states,
            panel_content_stamp(layers, layer_images),
        )
        rows = lru_lookup(self._layer_rows_cache, cache_key)
        if rows is None:
            held = held_ui_manifest(layers, total_frames)
            rows = render_layers_rows(
                layout,
                held,
                layer_images,
                active_id,
                vis_states,
                self._thumbnail_cache,
                scaled_font("title", output_size[0]),
                scaled_font("caption", output_size[0]),
            )
            lru_store_bounded(
                self._layer_rows_cache,
                cache_key,
                rows,
                DYNAMIC_SHELL_CACHE_LIMIT,
                DYNAMIC_SHELL_CACHE_MAX_BYTES,
                raster_bytes,
            )
        return rows

    def _load_icon(
        self, category: str, name: str, size: tuple[int, int]
    ) -> Image.Image:
        """Resolve one decorative icon against this instance's fallback cache."""
        return load_ui_icon(self._icon_fallback_cache, category, name, size)

    def __repr__(self) -> str:
        return "CapabilitiesPhotoshopUI()"


__all__ = ["CapabilitiesPhotoshopUI"]
