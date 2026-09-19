"""Reference-space geometry for the Photoshop shell, resolved to output pixels.

Pure mapping from an output size to the pixel edges the shell draws: no raster
is produced or retained here, and the same resolved values feed the painted
frame, the camera framing and the safe-area diagnostics, so a region boundary
cannot drift between what is drawn and what the debug overlay describes.
"""

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    DOCUMENT_RECT,
    ICON_MIN_PX,
    LAYER_ROW_HEIGHT,
    LAYERS_FOOTER_ICON_PX,
    LAYERS_PANEL_MAX_HEIGHT_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    LEFT_TOOLBAR_ICON_PX,
    LEFT_TOOLBAR_RIGHT,
    MIN_LAYERS_PANEL_HEIGHT,
    REFERENCE_SIZE,
    RIGHT_TOOLBAR_LEFT,
    SIDEBAR_ICON_PX,
    WORKSPACE_TOP,
    PhotoshopShellLayout,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    validate_positive_size,
)

# The rectangle type every region in this module returns.
ShellRect = tuple[int, int, int, int]


def _scale_rect(rect: ShellRect, output_size: tuple[int, int]) -> ShellRect:
    """Map a reference-space rectangle into output pixels.

    X and Y scale independently on purpose: the document viewport must adapt to
    the output ratio (FRD FR-002/FR-004), so a uniform factor would either clip
    the artwork or leave a matte. Icons do not use this helper - see
    ``icon_edge`` for the uniform scale that keeps them proportional.
    """
    scale_x = output_size[0] / REFERENCE_SIZE[0]
    scale_y = output_size[1] / REFERENCE_SIZE[1]
    return (
        round(rect[0] * scale_x),
        round(rect[1] * scale_y),
        round(rect[2] * scale_x),
        round(rect[3] * scale_y),
    )


def uniform_scale(output_size: tuple[int, int]) -> float:
    """Return the single scale factor shared by both axes of the shell chrome."""
    return min(
        output_size[0] / REFERENCE_SIZE[0],
        output_size[1] / REFERENCE_SIZE[1],
    )


def icon_edge(reference_px: int, output_size: tuple[int, int]) -> int:
    """Return one icon edge, scaled uniformly so it never outgrows its grid cell.

    Icon edges followed ``output_size[0]`` while the columns holding them follow
    ``output_size[1]``, so at the certified 1080x1920 output the glyphs grew
    1.53x against a 1.20x pitch (L-1). The reference edges in
    ``taxonomy_compositor_constant`` are calibrated at 1080x1920 - where the
    uniform factor is 1.2 - to reproduce the widths the old formulas produced.
    """
    return max(ICON_MIN_PX, round(reference_px * uniform_scale(output_size)))


def header_height(output_size: tuple[int, int]) -> int:
    """Return the header band's height, flush with the workspace top.

    The header must end exactly where the toolbars begin — no transparent
    gap between the two. Both edges therefore resolve from the same
    ``WORKSPACE_TOP`` reference line, scaled by the output height (the
    previous width-based formula painted an 80 px header against a 100 px
    toolbar top at the certified 1080x1920, leaving a 19 px hole).
    """
    return max(
        1,
        round(WORKSPACE_TOP * output_size[1] / REFERENCE_SIZE[1]),
    )


def layers_panel_bounds(output_size: tuple[int, int]) -> ShellRect:
    """Return the bottom Layers panel band, kept below the document viewport.

    The band's natural height scales with the canvas width, so on landscape or
    short layouts it can overrun the frame and lift its top edge above the
    document viewport, inverting the safe-area rects. It is capped at
    ``LAYERS_PANEL_MAX_HEIGHT_RATIO`` of the output height so the top never
    rises above the document top (X-C3).
    """
    width, height = output_size
    panel_height = min(
        round(height * LAYERS_PANEL_MAX_HEIGHT_RATIO),
        max(
            round(MIN_LAYERS_PANEL_HEIGHT),
            round(width * LAYERS_PANEL_WIDTH_RATIO),
        ),
    )
    return 0, height - panel_height, width, height


def panel_tab_height(output_size: tuple[int, int]) -> int:
    return max(34, round(36 * output_size[1] / REFERENCE_SIZE[1]))


def panel_controls_height(output_size: tuple[int, int]) -> int:
    return max(92, round(112 * output_size[1] / REFERENCE_SIZE[1]))


def panel_footer_height(output_size: tuple[int, int]) -> int:
    return max(62, round(64 * output_size[1] / REFERENCE_SIZE[1]))


def layer_row_height(output_size: tuple[int, int]) -> int:
    return max(54, round(LAYER_ROW_HEIGHT * output_size[1] / REFERENCE_SIZE[1]))


def layer_row_thumbnail_size(output_size: tuple[int, int]) -> int:
    return max(32, round(42 * output_size[0] / REFERENCE_SIZE[0]))


def layers_rows_top(output_size: tuple[int, int]) -> int:
    """Return the first row's top edge, below the tabs and the controls row."""
    return (
        layers_panel_bounds(output_size)[1]
        + panel_tab_height(output_size)
        + panel_controls_height(output_size)
    )


def layers_rows_region(output_size: tuple[int, int]) -> ShellRect:
    """Return the Layers rows band, clamped inside the frame.

    Everything the shell draws above and below this band depends on the output
    size alone, so it is the only region a visibility change repaints (P-2).
    """
    width, height = output_size
    panel_bottom = layers_panel_bounds(output_size)[3]
    top = max(0, min(layers_rows_top(output_size), height))
    return 0, top, width, max(top, min(panel_bottom, height))


def photoshop_document_rect(output_size: tuple[int, int]) -> ShellRect:
    """Return the adaptive Photoshop document viewport above the Layers panel."""
    left, top, right, _ = _scale_rect(DOCUMENT_RECT, output_size)
    return left, top, right, layers_panel_bounds(output_size)[1]


def shell_layout(output_size: tuple[int, int]) -> PhotoshopShellLayout:
    """Resolve every pixel edge one shell frame needs, from the output size.

    The chrome painter, the rows renderer and the safe-area diagnostics consume
    the same instance, because a utility may not import another utility and the
    drawing code must not recompute a boundary the cached rasters were keyed on.
    """
    left_toolbar = _scale_rect(
        (0, WORKSPACE_TOP, LEFT_TOOLBAR_RIGHT, REFERENCE_SIZE[1]), output_size
    )
    right_toolbar = _scale_rect(
        (RIGHT_TOOLBAR_LEFT, WORKSPACE_TOP, REFERENCE_SIZE[0], REFERENCE_SIZE[1]),
        output_size,
    )
    return PhotoshopShellLayout(
        header_height=header_height(output_size),
        header_logo_px=max(34, round(output_size[0] * 0.042)),
        left_toolbar=left_toolbar,
        right_toolbar=right_toolbar,
        toolbar_icon_px=icon_edge(LEFT_TOOLBAR_ICON_PX, output_size),
        sidebar_icon_px=icon_edge(SIDEBAR_ICON_PX, output_size),
        panel_bounds=layers_panel_bounds(output_size),
        tab_height=panel_tab_height(output_size),
        controls_height=panel_controls_height(output_size),
        footer_height=panel_footer_height(output_size),
        footer_icon_px=icon_edge(LAYERS_FOOTER_ICON_PX, output_size),
        document_viewport=photoshop_document_rect(output_size),
        rows_top=layers_rows_top(output_size),
        rows_region=layers_rows_region(output_size),
        row_height=layer_row_height(output_size),
        row_thumbnail_px=layer_row_thumbnail_size(output_size),
    )


def photoshop_safe_area_geometry(
    output_size: tuple[int, int],
) -> dict[str, ShellRect]:
    """Return runtime Photoshop shell regions for safe-area diagnostics."""
    validate_positive_size(output_size, "Photoshop UI output size must be positive")
    width, height = output_size
    band_height = header_height(output_size)
    workspace_top = round(WORKSPACE_TOP * height / REFERENCE_SIZE[1])
    _, panel_top, _, panel_bottom = layers_panel_bounds(output_size)
    left_toolbar_right = round(LEFT_TOOLBAR_RIGHT * width / REFERENCE_SIZE[0])
    right_toolbar_left = round(RIGHT_TOOLBAR_LEFT * width / REFERENCE_SIZE[0])
    document_left, document_top, document_right, document_bottom = (
        photoshop_document_rect(output_size)
    )
    document_margin = max(12, round(width * 0.012))
    return {
        "output": (0, 0, width, height),
        "header": (0, 0, width, band_height),
        "workspace": (0, workspace_top, width, panel_top),
        "left_toolbar": (0, workspace_top, left_toolbar_right, panel_top),
        "right_toolbar": (right_toolbar_left, workspace_top, width, panel_top),
        "document_viewport": (
            document_left,
            document_top,
            document_right,
            document_bottom,
        ),
        "document_safe": (
            document_left + document_margin,
            document_top + document_margin,
            document_right - document_margin,
            document_bottom - document_margin,
        ),
        "layers_panel": (0, panel_top, width, panel_bottom),
    }


__all__ = [
    "PhotoshopShellLayout",
    "header_height",
    "icon_edge",
    "layer_row_height",
    "layer_row_thumbnail_size",
    "layers_panel_bounds",
    "layers_rows_region",
    "layers_rows_top",
    "panel_controls_height",
    "panel_footer_height",
    "panel_tab_height",
    "photoshop_document_rect",
    "photoshop_safe_area_geometry",
    "shell_layout",
    "uniform_scale",
]
