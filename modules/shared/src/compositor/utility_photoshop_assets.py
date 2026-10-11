"""Photoshop shell asset loading: typeface, decorative icons, structural art.

Stateless as a utility must be: every cache that outlives one call is owned by
the caller and passed in, because a module-level dict would be shared by every
container in the process and could not be bounded per owner.
"""

import functools
import logging
from collections import OrderedDict
from pathlib import Path

from PIL import Image, ImageFont

from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    ICON_FALLBACK_CACHE_LIMIT,
    ICON_FALLBACK_CACHE_MAX_BYTES,
    REFERENCE_SIZE,
    TYPE_SCALE,
    VIEWPORT_TRANSPARENT,
)
from modules.shared.src.compositor.taxonomy_compositor_constant import (
    PHOTOSHOP_UI_PALETTE as PALETTE,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    PhotoshopUiAssetError,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    lru_lookup,
    lru_store_bounded,
    raster_bytes,
)

#: App logger held by the stdlib manager: a utility may import nothing above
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
    # The asset root is the workspace root, four levels up from this file:
    # compositor/ -> src/ -> shared/ -> modules/.
    return Path(__file__).resolve().parents[4] / "assets" / Path(*parts)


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


__all__ = [
    "IconFallbackCache",
    "header_logo",
    "load_ui_icon",
    "scaled_font",
]
