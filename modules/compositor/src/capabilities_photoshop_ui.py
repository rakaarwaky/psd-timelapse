"""Photoshop UI capability: owns the shell rasters, delegates all drawing.

The utilities it calls are stateless, so every cache that outlives one frame is
held here and passed in. One instance exists per compositor container, which is
what keeps two containers in one process from evicting - or being served by -
each other's frames.
"""

from collections import OrderedDict
from collections.abc import Mapping, Sequence

from PIL import Image

from modules.compositor.src.contract_photoshop_ui_protocol import (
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
    STATIC_SHELL_CACHE_LIMIT,
    STATIC_SHELL_CACHE_MAX_BYTES,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CanvasRect,
)
from modules.compositor.src.utility_photoshop_assets import (
    IconFallbackCache,
    header_logo,
    load_ui_icon,
    scaled_font,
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
