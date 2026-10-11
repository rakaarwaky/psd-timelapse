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

from pathlib import Path
from typing import Final

import pytest
from PIL import Image

from modules.shared.src.compositor import utility_photoshop_assets as assets
from modules.shared.src.compositor import utility_photoshop_geometry as geometry
from modules.shared.src.compositor import utility_photoshop_layers as layers
from modules.compositor.src.capabilities_interaction_ui import CapabilitiesInteractionUI
from modules.shared.src.compositor.taxonomy_compositor_vo import InteractionFrameContext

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


# ── Interaction UI: animation_type validation (FR-001 Error Handling) ──────
#
# _render_layer_overlay must reject animation_type values outside {none, drag,
# brush} with a capability-owned ValueError instead of silently falling through
# to the drag path.  The validation fires after _overlay_assets resolves, so the
# test fixture must contain all the assets the overlay path requires.


def _make_interaction_context(tmp_path: Path) -> InteractionFrameContext:
    """Build a minimal InteractionFrameContext with one active drag layer."""
    image = Image.new("RGBA", (10, 10), (255, 0, 0, 255))
    manifest = {
        "id": "layer-1",
        "name": "layer-1",
        "animation_type": "drag",
        "visible_range": [0, 100],
    }
    animator_layer = {
        "motion_keyframes": [
            {"frame": 0, "x": 0.0, "y": 0.0},
            {"frame": 100, "x": 50.0, "y": 50.0},
        ]
    }
    mapping = _make_canvas_mapping()
    return InteractionFrameContext(
        output_size=CERTIFIED_SIZE,
        scene_size=CERTIFIED_SIZE,
        scene_origin=(0, 0),
        document_rect=(0, 0, CERTIFIED_SIZE[0], CERTIFIED_SIZE[1]),
        texture_dir=tmp_path,
        layer_images={"layer-1": ((0, 0, 10, 10), image)},
        manifest_layers=[manifest],
        animator_layers={"layer-1": animator_layer},
        canvas_mapping=mapping,
    )


def _make_canvas_mapping():
    """Build a valid CanvasMapping for test fixtures without running the full pipeline."""
    from modules.shared.src.compositor.taxonomy_compositor_vo import CanvasMapping

    return CanvasMapping.from_scene_bounds(
        output_size=CERTIFIED_SIZE,
        scene_size=CERTIFIED_SIZE,
        scene_origin=(0, 0),
    )


def test_unknown_animation_type_raises_value_error(tmp_path: Path) -> None:
    """An animation_type outside {none, drag, brush} is a manifest contract error.

    ``fade`` is not in ``ANIMATED_TEXTURE_TYPES`` so ``is_layer_active_at_frame``
    returns False and ``_overlay_assets`` exits before the validation gate.  To
    exercise the gate directly, the active-layer check is monkey-patched to pass
    through; the ValueError message is then asserted verbatim.
    """
    import modules.compositor.src.capabilities_interaction_ui as _cui

    context = _make_interaction_context(tmp_path)
    manifest = context.manifest_layers[0]
    manifest["animation_type"] = "fade"

    original_gate = _cui.is_layer_active_at_frame
    _cui.is_layer_active_at_frame = lambda m, f: True  # type: ignore[assignment]
    try:
        cap = CapabilitiesInteractionUI()
        with pytest.raises(ValueError, match="Unsupported animation_type 'fade'"):
            cap.generate_interaction_ui(context, 50)
    finally:
        _cui.is_layer_active_at_frame = original_gate


def test_none_animation_type_does_not_raise(tmp_path: Path) -> None:
    """animation_type 'none' passes the validation gate without raising.

    ``none`` is not in ``ANIMATED_TEXTURE_TYPES`` so the active-layer gate returns
    False and the loop exits cleanly — no overlay is drawn and no error is raised.
    The stored texture is a fully transparent plane.
    """
    context = _make_interaction_context(tmp_path)
    context.manifest_layers[0]["animation_type"] = "none"
    cap = CapabilitiesInteractionUI()
    path = cap.generate_interaction_ui(context, 50)
    assert path.name == "interaction-000050.png"
