from collections import namedtuple
from collections.abc import Mapping
from types import MappingProxyType
from typing import Final

from modules.shared.src.common.taxonomy_common_constant import (
    CANVAS_CENTER_X as _CANVAS_CENTER_X,
)
from modules.shared.src.common.taxonomy_common_constant import (
    CANVAS_CENTER_Y as _CANVAS_CENTER_Y,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FPS as _DEFAULT_FPS,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_HEIGHT as _DEFAULT_HEIGHT,
)
from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_WIDTH as _DEFAULT_WIDTH,
)

# ── Memory ──
DEFAULT_MEMORY_LIMIT_MB: Final = 512
# PSD extraction materializes every visible root raster (plus its RGBA
# conversion) at once, so scene memory scales with the sum of layer pixel
# areas rather than the compressed file size. The decoded-layer budget ties
# that peak to the run's memory limit: extraction refuses a document whose
# visible root layers would already claim it, with an actionable error,
# instead of letting the process die mid-render (or mid-composite).
PSD_EXTRACTION_MAX_BYTES: Final = DEFAULT_MEMORY_LIMIT_MB * 1024 * 1024

# ── Resolution ──
DEFAULT_WIDTH: Final = _DEFAULT_WIDTH
DEFAULT_HEIGHT: Final = _DEFAULT_HEIGHT
CANONICAL_ANIMATOR_WIDTH: Final = 1920.0
CANONICAL_ANIMATOR_HEIGHT: Final = 1080.0
CANVAS_CENTER_X: Final = _CANVAS_CENTER_X
CANVAS_CENTER_Y: Final = _CANVAS_CENTER_Y

# ── Canvas Ratios ──
DOCUMENT_LEFT_RATIO: Final = 0.10
DOCUMENT_RIGHT_RATIO: Final = 0.90
DOCUMENT_TOP_RATIO: Final = 0.135
DOCUMENT_BOTTOM_RATIO: Final = 0.559375
LAYERS_PANEL_WIDTH_RATIO: Final = 0.52
MIN_LAYERS_PANEL_HEIGHT: Final = 420.0
# The panel band is sized from the canvas width; on landscape or short layouts
# that derived height can exceed the space left under the document viewport and
# push the panel top above the document top, inverting the safe-area rects. The
# band may never take more than this fraction of the output height (X-C3).
LAYERS_PANEL_MAX_HEIGHT_RATIO: Final = 0.5

# ── Frame Rate ──
DEFAULT_FPS: Final = _DEFAULT_FPS

# ── Cursor ──
DEFAULT_CURSOR_OPACITY: Final = 0.8
DEFAULT_CURSOR_SIZE: Final = 20

# ── Content Scale ──
MIN_CONTENT_SCALE: Final = 0.01
MAX_CONTENT_SCALE: Final = 1.0

# ── Scene & Safe Zone ──
SAFE_ZONE_FIT_FACTOR: Final = 0.92
SAFE_ZONE_MARGIN_PX: Final = 24
SAFE_ZONE_MARGIN_RATIO: Final = 0.04
DOCUMENT_SAFE_INSET_PX: Final = 12
DEFAULT_CAMERA_DISTANCE: Final = 1800.0
DEFAULT_CAMERA_TRANSITION_FRAMES: Final = 24

# ── Scene Depth ──
SCENE_DEPTH_STEP: Final = 1.0
# The document canvas sits behind every animated plane at this depth.
DOCUMENT_CANVAS_PLANE_Z: Final = -100.0

# ── Animation Types ──
ANIMATED_TEXTURE_TYPES: Final = frozenset({"brush", "drag"})

# ── Camera Tuning ──
DEFAULT_FOCAL_LENGTH: Final = 52.0
CAMERA_DAMPING_FACTOR: Final = 0.85
CAMERA_PAN_ATTENUATION: Final = 1.0
CAMERA_PAN_BOUND: Final = 600.0
CAMERA_ZOOM_MIN: Final = 1.0
CAMERA_ZOOM_MAX: Final = 3.2
# Automatic outro direction: begin the pull-back before the final action ends,
# retain a little camera energy, then settle exactly on the overview.
OUTRO_CAMERA_LEAD_FRAMES: Final = 18
OUTRO_CAMERA_SETTLE_FRAMES: Final = 54
OUTRO_CAMERA_RESIDUAL_ZOOM: Final = 0.035
OUTRO_CAMERA_DRIFT_MAX: Final = 24.0
# The Photoshop shell is sized once in canonical world space. A small margin
# avoids sampling seams; all visible movement comes from the shared camera.
UI_OVERSCAN_MARGIN: Final = 1.02

# AN-05: camera and cursor trail the primary artwork by a few frames. These are
# deterministic temporal offsets, not runtime state, so random-access rendering
# produces the same frame as sequential rendering.
CAMERA_FOLLOW_THROUGH_FRAMES: Final = 3
CURSOR_FOLLOW_THROUGH_FRAMES: Final = 2
CURSOR_FOLLOW_THROUGH_STRENGTH: Final = 0.35

# ── Debug Renderer ──
TILE_SIZE: Final = 32
SAFE_GRID_DIVISIONS: Final = 4

# ── Manifest UI ──
BRUSH_OBJECT_RADIUS_SCALE: Final = 0.28
BRUSH_MIN_RADIUS: Final = 8.0
MOUSE_POINTER_SIZE: Final = 96
# Arrow-tip hotspot inside the MOUSE_POINTER_SIZE tile, measured on
# assets/macos_cursor.png after the LANCZOS resize (alpha>128 mask min) so
# the tip — not the sprite corner — lands on the recorded pointer point.
MOUSE_POINTER_HOTSPOT: Final = (4, 5)

# ── Texture Store ──
TEXTURE_STORE_LIMIT: Final = 512
# The entry count above is not a memory ceiling: every stored value is a whole
# rendered plane, and for the textures that never reach disk (the PSD's base
# layers, the per-frame brush reveals, the per-frame interaction overlay) this
# store is their only owner. A 300-frame CPU render of
# fixtures/sycan-front-shirt.psd at 1080x1920 measured it saturated at 512
# entries / 1293.8 MiB, flat from frame 150, while one frame only ever reads
# back 24.2 MiB of base planes plus the 10.1 MiB it wrote (4 keys x 2.53 MiB
# mean). The budget is therefore sized in full certified frames:
#   16 x 1080x1920 RGBA (8,294,400 B) = 132,710,400 B -> 128 MiB = 134,217,728 B
# which keeps ~3.7x the measured per-frame working set, a quarter of
# DEFAULT_MEMORY_LIMIT_MB, and one tenth of the unbounded peak.
TEXTURE_STORE_MAX_BYTES: Final = 128 * 1024 * 1024

# ── Brush Reveal & Caches ──
REVEAL_AXIS_Y: Final = "y"
REVEAL_AXIS_X: Final = "x"
SILHOUETTE_CACHE_LIMIT: Final = 32
REVEAL_CACHE_LIMIT: Final = 512
# Entry counts alone cannot bound these caches: every value is a decoded raster
# whose size follows the document and the output resolution, so a 512-entry
# reveal cache is 512 x (up to 8.29 MB at 1080x1920 RGBA). The byte budgets are
# the real ceiling, sized from one full frame at that output: ~15 frames' worth
# of revealed tiles, and ~15 full-size silhouette alphas (mode L, 1 byte/px).
REVEAL_CACHE_MAX_BYTES: Final = 128 * 1024 * 1024
SILHOUETTE_CACHE_MAX_BYTES: Final = 32 * 1024 * 1024

# ── Photoshop UI palette (UIUX V-3) ──
# Field names say what a colour means on screen, not which widget happens to use
# it, so a theme change touches one instance instead of the scattered literals it
# replaced. Values are byte-identical to the pre-palette constants: this shell is
# burned into every certified frame, so the rename could not move a single value.
# `namedtuple` rather than a class statement because a `_constant` file may only
# hold constant declarations (AES401); the generated type is still frozen.
PhotoshopUiPalette: Final = namedtuple(
    "PhotoshopUiPalette",
    (
        "surface_base",
        "surface_header",
        "surface_raised",
        "surface_tab_strip",
        "surface_selected",
        "viewport_backdrop",
        "control_field",
        "control_field_border",
        "row_separator",
        "thumbnail_backdrop",
        "brand_block",
        "border_default",
        "text_primary",
        "text_muted",
        "glyph_primary",
        "accent_primary",
    ),
)

PHOTOSHOP_UI_PALETTE: Final = PhotoshopUiPalette(
    surface_base=(38, 38, 38, 255),
    surface_header=(30, 30, 30, 255),
    surface_raised=(43, 43, 43, 255),
    surface_tab_strip=(50, 50, 50, 255),
    surface_selected=(61, 61, 61, 255),
    viewport_backdrop=(83, 83, 83, 255),
    control_field=(56, 56, 56, 255),
    control_field_border=(0, 0, 0, 255),
    row_separator=(48, 48, 48, 255),
    thumbnail_backdrop=(245, 245, 245, 255),
    brand_block=(0, 30, 54, 255),
    border_default=(62, 62, 62, 255),
    text_primary=(224, 224, 224, 255),
    text_muted=(149, 149, 149, 255),
    glyph_primary=(210, 210, 210, 255),
    accent_primary=(38, 128, 235, 255),
)

# The document viewport is painted by the compositor behind the shell plane, so
# the shell keeps it neutral-transparent instead of giving it a palette surface.
VIEWPORT_TRANSPARENT: Final = (0, 0, 0, 0)

# ── Photoshop UI Shell (reference space) ──
REFERENCE_SIZE: Final = (706, 1600)
DOCUMENT_RECT: Final = (
    round(REFERENCE_SIZE[0] * DOCUMENT_LEFT_RATIO),
    round(REFERENCE_SIZE[1] * DOCUMENT_TOP_RATIO),
    round(REFERENCE_SIZE[0] * DOCUMENT_RIGHT_RATIO),
    round(REFERENCE_SIZE[1] * DOCUMENT_BOTTOM_RATIO),
)
WORKSPACE_TOP: Final = 83
LEFT_TOOLBAR_RIGHT: Final = 58
RIGHT_TOOLBAR_LEFT: Final = 648
CANVAS_COLOR: Final = PHOTOSHOP_UI_PALETTE.viewport_backdrop
PANEL_COLOR: Final = PHOTOSHOP_UI_PALETTE.surface_base
TOOLBAR_COLOR: Final = PHOTOSHOP_UI_PALETTE.surface_raised
BORDER_COLOR: Final = PHOTOSHOP_UI_PALETTE.border_default
TEXT_COLOR: Final = PHOTOSHOP_UI_PALETTE.text_primary
MUTED_COLOR: Final = PHOTOSHOP_UI_PALETTE.text_muted
ACCENT_COLOR: Final = PHOTOSHOP_UI_PALETTE.accent_primary
SELECTED_COLOR: Final = PHOTOSHOP_UI_PALETTE.surface_selected
LAYER_ROW_HEIGHT: Final = 66

# ── Photoshop UI typography (UIUX V-2) ──
# One token per visual role, measured in reference-space pixels at
# REFERENCE_SIZE[0] with the floor the previous per-call-site formulas used.
# `scaled_font()` in utility_photoshop_assets.py is the only place that turns a
# token plus an output width into a font, so the hierarchy survives a
# resolution change. `display` is not a round number because it converts the
# header label ratio (0.018 * REFERENCE_SIZE[0]) that produced the certified
# 19 px header at 1080 px wide; rounding it to 13 would have moved that text.
Typeface: Final = namedtuple("Typeface", ("reference_px", "min_px"))

TYPE_SCALE: Final[Mapping[str, Typeface]] = MappingProxyType(
    {
        "display": Typeface(12.708, 14),
        "title": Typeface(16.0, 14),
        "body": Typeface(15.0, 14),
        "caption": Typeface(12.0, 12),
    }
)

# ── Photoshop UI icon grid (UIUX L-1) ──
# Reference-space icon edges. They scale with min(scale_x, scale_y) so an icon
# never grows faster than the vertical pitch of the grid it sits in. The values
# are calibrated at the certified 1080x1920 output, where the uniform factor is
# 1.2: 23 -> 28, 22 -> 26, 20 -> 24, which are the widths the previous
# width-proportional formulas (0.026, 0.024, 0.022 of 1080) produced.
LEFT_TOOLBAR_ICON_PX: Final = 23
SIDEBAR_ICON_PX: Final = 22
LAYERS_FOOTER_ICON_PX: Final = 20
ICON_MIN_PX: Final = 16

# ── Layers panel controls row ratios (UIUX L-4) ──
# Fractions of the panel width, each calibrated against the absolute pixel
# offset it replaced so the certified 1080x1920 frame keeps its positions.
BLEND_FIELD_LEFT_RATIO: Final = 22 / DEFAULT_WIDTH
BLEND_FIELD_RIGHT_RATIO: Final = 590 / DEFAULT_WIDTH
BLEND_FIELD_TEXT_RATIO: Final = 38 / DEFAULT_WIDTH
OPACITY_LABEL_RATIO: Final = 645 / DEFAULT_WIDTH
OPACITY_VALUE_RATIO: Final = 800 / DEFAULT_WIDTH
CONTROLS_EDGE_INSET_PX: Final = 18
CONTROLS_MIN_GUTTER_PX: Final = 16

# ── Layers panel rows ──
LAYERS_OVERFLOW_INSET_PX: Final = 24
# Single owner of the layer-name character cap (UIUX A-5). Truncation is display
# policy, so only the layers-panel row renderer applies it; VOs and the manifest
# carry the full PSD name.
LAYER_NAME_MAX_CHARS: Final = 50
LAYER_NAME_ELLIPSIS: Final = "…"
LAYERS_ROW_TEXT_TRAILING_PX: Final = 16

# ── Photoshop UI resolved shell layout (output space) ──
# Every pixel edge the shell draws, resolved once from an output size. The
# geometry utility is the only producer and the chrome, rows and safe-area
# consumers all read the same instance, so a region boundary cannot drift
# between the frame that is painted and the diagnostics that describe it.
# `namedtuple` rather than a class statement because a `_constant` file may only
# hold constant declarations (AES401); the generated type is still frozen.
PhotoshopShellLayout: Final = namedtuple(
    "PhotoshopShellLayout",
    (
        "header_height",
        "header_logo_px",
        "left_toolbar",
        "right_toolbar",
        "toolbar_icon_px",
        "sidebar_icon_px",
        "panel_bounds",
        "tab_height",
        "controls_height",
        "footer_height",
        "footer_icon_px",
        "document_viewport",
        "rows_top",
        "rows_region",
        "row_height",
        "row_thumbnail_px",
    ),
)
LEFT_TOOLBAR_ICONS: Final = (
    "icon_move.png",
    "icon_marquee.png",
    "icon_lasso.png",
    "icon_wand.png",
    "icon_crop.png",
    "icon_brush.png",
    "icon_eraser.png",
    "icon_gradient.png",
    "icon_eyedropper.png",
    "icon_text.png",
    "icon_hand.png",
    "icon_zoom.png",
    "icon_mac_cursor.png",
)
LEFT_TOOLBAR_YS: Final = (
    112,
    187,
    262,
    337,
    412,
    487,
    562,
    637,
    712,
    787,
    862,
    937,
    1012,
)
SIDEBAR_ICONS: Final = (
    "icon_layer.png",
    "icon_setting.png",
    "icon_color_palette.png",
    "icon_history.png",
)
SIDEBAR_YS: Final = (112, 180, 248, 316)

# Entry counts alone cannot bound the shell caches: every value is a decoded
# raster whose size follows the output resolution, so the limits below are the
# *count* ceiling and the *_MAX_BYTES ceilings are the real ones. Arithmetic, at
# 4 bytes per RGBA pixel:
#   static base  1080x1920 = 8,294,400 B -> 16 entries = 126.6 MiB, so 24 MiB
#     keeps three full frames' worth (the certified size plus two other
#     resolutions one session touches: 720x1280 = 3,686,400 B, 540x960 =
#     2,073,600 B; all three together are 14.1 MB).
#   rows strip   1080x385  = 1,663,200 B -> 64 entries = 101.5 MiB, so 32 MiB
#     keeps ~20 strips, one per visibility pattern of a 20-layer manifest, and
#     never evicts a pattern the certified 4-row panel renders.
#   layer thumb  the value pins its source layer, so the entry costs the whole
#     layer: 1254x1298 = 6,510,768 B plus the certified 64x64 row thumbnail =
#     16,384 B -> 256 entries = 1.56 GiB, so 128 MiB keeps ~20 full-size layer
#     sources pinned, which is more layers than a single PSD's rows band ever
#     shows at once.
#   icon fallback was an uncapped dict; a certified placeholder is 28x28 =
#     3,136 B, so 64 entries are 200,704 B and 1 MiB still bounds a session
#     rendering at output sizes where an icon edge exceeds 64 px.
STATIC_SHELL_CACHE_LIMIT: Final = 16
STATIC_SHELL_CACHE_MAX_BYTES: Final = 24 * 1024 * 1024
DYNAMIC_SHELL_CACHE_LIMIT: Final = 64
DYNAMIC_SHELL_CACHE_MAX_BYTES: Final = 32 * 1024 * 1024
THUMBNAIL_CACHE_LIMIT: Final = 256
THUMBNAIL_CACHE_MAX_BYTES: Final = 128 * 1024 * 1024
ICON_FALLBACK_CACHE_LIMIT: Final = 64
ICON_FALLBACK_CACHE_MAX_BYTES: Final = 1024 * 1024

# ── Debug Visualiser Colours (UIUX V-4) ──
# The safe-area overlay shares the shell's neutrals so a debug frame reads on the
# same surfaces the product draws, and keeps its diagnostic hues as named tokens
# instead of inline literals. These never reach a certified frame: the overlay
# runs on the CLI debug surface only.
DEBUG_PLATE_ALPHA: Final = 230
DEBUG_PLATE_FILL: Final = (
    PHOTOSHOP_UI_PALETTE.surface_base[0],
    PHOTOSHOP_UI_PALETTE.surface_base[1],
    PHOTOSHOP_UI_PALETTE.surface_base[2],
    DEBUG_PLATE_ALPHA,
)
DEBUG_INK: Final = PHOTOSHOP_UI_PALETTE.text_primary
DEBUG_INK_SOFT: Final = (
    PHOTOSHOP_UI_PALETTE.text_primary[0],
    PHOTOSHOP_UI_PALETTE.text_primary[1],
    PHOTOSHOP_UI_PALETTE.text_primary[2],
    220,
)
DEBUG_OUTPUT_BORDER_WIDTH: Final = 8
DEBUG_SHEET_BACKDROP: Final = PHOTOSHOP_UI_PALETTE.surface_base
DEBUG_CHECKER_LIGHT: Final = (220, 220, 220, 255)
DEBUG_CHECKER_DARK: Final = (185, 185, 185, 255)
DEBUG_SAFE_AREA_LINE: Final = (40, 220, 120, 255)
DEBUG_SAFE_AREA_GRID: Final = (40, 150, 220, 220)
DEBUG_CENTER_CROSS: Final = (235, 35, 45, 255)
# Keys match the region names photoshop_safe_area_geometry() returns, in the
# draw order the overlay has always used.
DEBUG_REGION_OUTLINES: Final[Mapping[str, tuple[tuple[int, int, int, int], int]]] = (
    MappingProxyType(
        {
            "header": ((255, 110, 110, 255), 4),
            "workspace": ((90, 190, 255, 255), 3),
            "left_toolbar": ((70, 150, 255, 255), 4),
            "right_toolbar": ((170, 100, 255, 255), 4),
            "document_viewport": ((250, 190, 20, 255), 6),
            "layers_panel": ((180, 120, 255, 255), 4),
        }
    )
)

# ── Messages ──
OUTPUT_SIZE_ERROR: Final = "Output size must be positive"

__all__ = [
    "ACCENT_COLOR",
    "ANIMATED_TEXTURE_TYPES",
    "BLEND_FIELD_LEFT_RATIO",
    "BLEND_FIELD_RIGHT_RATIO",
    "BLEND_FIELD_TEXT_RATIO",
    "BORDER_COLOR",
    "BRUSH_MIN_RADIUS",
    "BRUSH_OBJECT_RADIUS_SCALE",
    "CAMERA_DAMPING_FACTOR",
    "CAMERA_FOLLOW_THROUGH_FRAMES",
    "CAMERA_PAN_ATTENUATION",
    "CAMERA_PAN_BOUND",
    "CAMERA_ZOOM_MAX",
    "CAMERA_ZOOM_MIN",
    "CANONICAL_ANIMATOR_HEIGHT",
    "CANONICAL_ANIMATOR_WIDTH",
    "CANVAS_CENTER_X",
    "CANVAS_CENTER_Y",
    "CANVAS_COLOR",
    "CONTROLS_EDGE_INSET_PX",
    "CONTROLS_MIN_GUTTER_PX",
    "CURSOR_FOLLOW_THROUGH_FRAMES",
    "CURSOR_FOLLOW_THROUGH_STRENGTH",
    "DEBUG_CENTER_CROSS",
    "DEBUG_CHECKER_DARK",
    "DEBUG_CHECKER_LIGHT",
    "DEBUG_INK",
    "DEBUG_INK_SOFT",
    "DEBUG_OUTPUT_BORDER_WIDTH",
    "DEBUG_PLATE_ALPHA",
    "DEBUG_PLATE_FILL",
    "DEBUG_REGION_OUTLINES",
    "DEBUG_SAFE_AREA_GRID",
    "DEBUG_SAFE_AREA_LINE",
    "DEBUG_SHEET_BACKDROP",
    "DEFAULT_CAMERA_DISTANCE",
    "DEFAULT_CAMERA_TRANSITION_FRAMES",
    "DEFAULT_CURSOR_OPACITY",
    "DEFAULT_CURSOR_SIZE",
    "DEFAULT_FOCAL_LENGTH",
    "DEFAULT_FPS",
    "DEFAULT_HEIGHT",
    "DEFAULT_MEMORY_LIMIT_MB",
    "DEFAULT_WIDTH",
    "DOCUMENT_BOTTOM_RATIO",
    "DOCUMENT_LEFT_RATIO",
    "DOCUMENT_RECT",
    "DOCUMENT_RIGHT_RATIO",
    "DOCUMENT_SAFE_INSET_PX",
    "DOCUMENT_TOP_RATIO",
    "DYNAMIC_SHELL_CACHE_LIMIT",
    "DYNAMIC_SHELL_CACHE_MAX_BYTES",
    "ICON_FALLBACK_CACHE_LIMIT",
    "ICON_FALLBACK_CACHE_MAX_BYTES",
    "ICON_MIN_PX",
    "LAYERS_FOOTER_ICON_PX",
    "LAYERS_OVERFLOW_INSET_PX",
    "LAYERS_PANEL_MAX_HEIGHT_RATIO",
    "LAYERS_PANEL_WIDTH_RATIO",
    "LAYERS_ROW_TEXT_TRAILING_PX",
    "LAYER_NAME_ELLIPSIS",
    "LAYER_NAME_MAX_CHARS",
    "LAYER_ROW_HEIGHT",
    "LEFT_TOOLBAR_ICONS",
    "LEFT_TOOLBAR_ICON_PX",
    "LEFT_TOOLBAR_RIGHT",
    "LEFT_TOOLBAR_YS",
    "MAX_CONTENT_SCALE",
    "MIN_CONTENT_SCALE",
    "MIN_LAYERS_PANEL_HEIGHT",
    "MOUSE_POINTER_HOTSPOT",
    "MOUSE_POINTER_SIZE",
    "MUTED_COLOR",
    "OPACITY_LABEL_RATIO",
    "OPACITY_VALUE_RATIO",
    "OUTPUT_SIZE_ERROR",
    "OUTRO_CAMERA_DRIFT_MAX",
    "OUTRO_CAMERA_LEAD_FRAMES",
    "OUTRO_CAMERA_RESIDUAL_ZOOM",
    "OUTRO_CAMERA_SETTLE_FRAMES",
    "PANEL_COLOR",
    "PHOTOSHOP_UI_PALETTE",
    "PSD_EXTRACTION_MAX_BYTES",
    "REFERENCE_SIZE",
    "REVEAL_AXIS_X",
    "REVEAL_AXIS_Y",
    "REVEAL_CACHE_LIMIT",
    "REVEAL_CACHE_MAX_BYTES",
    "SAFE_GRID_DIVISIONS",
    "SAFE_ZONE_FIT_FACTOR",
    "SAFE_ZONE_MARGIN_PX",
    "SAFE_ZONE_MARGIN_RATIO",
    "SCENE_DEPTH_STEP",
    "SELECTED_COLOR",
    "SIDEBAR_ICONS",
    "SIDEBAR_ICON_PX",
    "SIDEBAR_YS",
    "SILHOUETTE_CACHE_LIMIT",
    "SILHOUETTE_CACHE_MAX_BYTES",
    "STATIC_SHELL_CACHE_LIMIT",
    "STATIC_SHELL_CACHE_MAX_BYTES",
    "TEXTURE_STORE_LIMIT",
    "TEXTURE_STORE_MAX_BYTES",
    "TEXT_COLOR",
    "THUMBNAIL_CACHE_LIMIT",
    "THUMBNAIL_CACHE_MAX_BYTES",
    "TILE_SIZE",
    "TOOLBAR_COLOR",
    "TYPE_SCALE",
    "UI_OVERSCAN_MARGIN",
    "VIEWPORT_TRANSPARENT",
    "WORKSPACE_TOP",
    "PhotoshopShellLayout",
    "PhotoshopUiPalette",
    "Typeface",
]
