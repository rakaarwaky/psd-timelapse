"""Scene geometry for the full-frame document viewport and safe area.

Pure mapping from an output size to the pixel edges of the document viewport
and the safe-area diagnostics: no raster is produced or retained here, and the
same resolved values feed the scene layout and the safe-area diagnostics.
"""

from modules.compositor.src.taxonomy_compositor_vo import (
    validate_positive_size,
)

# The rectangle type every region in this module returns.
ShellRect = tuple[int, int, int, int]


def document_viewport_rect(output_size: tuple[int, int]) -> ShellRect:
    """Return the full-frame document viewport for the given output size."""
    validate_positive_size(output_size, "Output size must be positive")
    width, height = output_size
    return 0, 0, width, height


def safe_area_geometry(
    output_size: tuple[int, int],
) -> dict[str, ShellRect]:
    """Return runtime viewport regions for safe-area diagnostics."""
    left, top, right, bottom = document_viewport_rect(output_size)
    margin = max(12, round((right - left) * 0.012))
    return {
        "output": (left, top, right, bottom),
        "document_viewport": (left, top, right, bottom),
        "document_safe": (
            left + margin,
            top + margin,
            right - margin,
            bottom - margin,
        ),
    }


__all__ = [
    "document_viewport_rect",
    "safe_area_geometry",
]
