"""Guards for the two paths the shell utilities used to declare unreachable.

Both branches below are reachable from a caller mistake, not from a corrupted
environment: a typography token that is not in ``TYPE_SCALE``, and an output size
so small that the Layers rows region collapses to zero area. They were previously
marked as unreachable instead of tested, which meant a refactor could silently
change what each one returns. Each is now exercised directly, so the exclusion is
gone and the behaviour is pinned.

The degenerate-region case is built by replacing the region on a real certified
layout rather than by inventing a layout by hand, so the guard still runs against
the same field order the geometry utility produces.
"""

from typing import Final

import pytest

from modules.compositor.src import utility_photoshop_assets as assets
from modules.compositor.src import utility_photoshop_geometry as geometry
from modules.compositor.src import utility_photoshop_layers as layers

CERTIFIED_SIZE: Final = (1080, 1920)
TOTAL_FRAMES: Final = 101

ONE_LAYER: Final = ({"id": "layer-1", "name": "sleeve"},)


def test_unknown_typography_token_raises_value_error() -> None:
    """A token outside ``TYPE_SCALE`` is a caller error, stated as one."""
    with pytest.raises(ValueError, match="unknown typography token: headline"):
        assets.scaled_font("headline", CERTIFIED_SIZE[0])


@pytest.mark.parametrize(
    "rows_region",
    [
        pytest.param((0, 0, 0, 0), id="zero-width-and-height"),
        pytest.param((0, 1535, 0, 1920), id="zero-width"),
        pytest.param((0, 1535, 540, 1535), id="zero-height"),
    ],
)
def test_degenerate_rows_region_returns_empty_transparent_strip(
    rows_region: tuple[int, int, int, int],
) -> None:
    """A collapsed rows region paints nothing instead of dividing or indexing."""
    layout = geometry.shell_layout(CERTIFIED_SIZE)._replace(rows_region=rows_region)
    strip = layers.render_layers_rows(
        layout,
        ONE_LAYER,
        {},
        "layer-1",
        (True,),
        layers.LayerThumbnailCache(),
        assets.scaled_font("title", CERTIFIED_SIZE[0]),
        assets.scaled_font("caption", CERTIFIED_SIZE[0]),
    )
    assert strip.mode == "RGBA"
    assert strip.getbbox() is None
    assert strip.size == (
        max(0, rows_region[2]),
        max(0, rows_region[3] - rows_region[1]),
    )


def test_certified_rows_region_still_paints_after_the_guard() -> None:
    """The guard must not swallow the normal path: the certified strip has ink."""
    layout = geometry.shell_layout(CERTIFIED_SIZE)
    strip = layers.render_layers_rows(
        layout,
        ONE_LAYER,
        {},
        "layer-1",
        (True,),
        layers.LayerThumbnailCache(),
        assets.scaled_font("title", CERTIFIED_SIZE[0]),
        assets.scaled_font("caption", CERTIFIED_SIZE[0]),
    )
    assert strip.getbbox() is not None
