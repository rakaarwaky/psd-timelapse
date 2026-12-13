"""Reference-space geometry for document rect and safe area, resolved to output pixels.

Pure mapping from an output size to the pixel edges of the document viewport
and the safe-area diagnostics: no raster is produced or retained here, and the
same resolved values feed the painted frame and the safe-area diagnostics, so a
region boundary cannot drift between what is drawn and what the debug overlay
describes.
"""

from modules.compositor.src.taxonomy_compositor_constant import (
    DOCUMENT_RECT,
    LAYERS_PANEL_MAX_HEIGHT_RATIO,
    LAYERS_PANEL_WIDTH_RATIO,
    LEFT_TOOLBAR_RIGHT,
    MIN_LAYERS_PANEL_HEIGHT,
    REFERENCE_SIZE,
    RIGHT_TOOLBAR_LEFT,
    WORKSPACE_TOP,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    validate_positive_size,
)

# The rectangle type every region in this module returns.
ShellRect = tuple[int, int, int, int]


def _scale_rect(rect: ShellRect, output_size: tuple[int, int]) -> ShellRect:
    """Map a reference-space rectangle into output pixels.

    X and Y scale independently on purpose: the document viewport must adapt to
    the output ratio (FRD FR-002/FR-004), so a uniform factor would either clip
    the artwork or leave a matte.
    """
    scale_x = output_size[0] / REFERENCE_SIZE[0]
    scale_y = output_size[1] / REFERENCE_SIZE[1]
    return (
        round(rect[0] * scale_x),
        round(rect[1] * scale_y),
        round(rect[2] * scale_x),
        round(rect[3] * scale_y),
    )


def header_height(output_size: tuple[int, int]) -> int:
    """Return the header band's height, flush with the workspace top."""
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


def photoshop_document_rect(output_size: tuple[int, int]) -> ShellRect:
    """Return the adaptive Photoshop document viewport above the Layers panel."""
    left, top, right, _ = _scale_rect(DOCUMENT_RECT, output_size)
    return left, top, right, layers_panel_bounds(output_size)[1]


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
    "header_height",
    "layers_panel_bounds",
    "photoshop_document_rect",
    "photoshop_safe_area_geometry",
]
