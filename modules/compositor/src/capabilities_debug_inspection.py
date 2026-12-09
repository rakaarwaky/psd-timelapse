"""Compositor capability: assemble and rasterize visual-debug frames (ARCH S1).

Owns what the CLI debug surface used to do inline — turn mapped scene layers
plus a camera state into one ``SceneFrame``, rasterize it with the software
rasterizer, and draw the safe-area audit on top — so diagnostic output and the
production pipeline share the same scene-graph semantics.
"""

from pathlib import Path

from PIL import Image

from modules.compositor.src.contract_compositor_debug_protocol import (
    ICompositorDebugProtocol,
)
from modules.compositor.src.utility_debug_visualizer import (
    checkerboard,
    draw_safe_area_grid,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.contract_rasterizer_protocol import (
    IRasterizerProtocol,
)
from modules.shared.src.taxonomy_compositor_debug_vo import (
    DebugCursorFrameRequestVO,
    DebugFrameRequestVO,
)
from modules.shared.src.taxonomy_compositor_vo import (
    SceneFrame,
)
from modules.shared.src.utility_photoshop_geometry import (
    photoshop_safe_area_geometry,
)
from modules.shared.src.utility_texture_registry import (
    peek_texture,
    with_inline_pixels,
)


# ─── Block 1: Module Declaration ───
class CapabilitiesDebugInspection(ICompositorDebugProtocol):
    """Renders the diagnostic frames the debug surfaces request."""

    def __init__(self, rasterizer: IRasterizerProtocol) -> None:
        self._rasterizer = rasterizer

    # ─── Block 2: Module Contract ───
    def compose_debug_frame(self, request: DebugFrameRequestVO) -> FilePath:
        """Rasterize one mockup frame over the audit checkerboard and save it."""
        scene_frame = SceneFrame(
            frame_index=request.frame_index,
            layers=tuple(with_inline_pixels(request.layers)),
            camera=request.camera,
            output_size=request.output_size,
        )
        output = checkerboard(request.output_size)
        output.alpha_composite(self._rasterizer.rasterize(scene_frame))
        regions = photoshop_safe_area_geometry(request.output_size)
        draw_safe_area_grid(
            output, regions, frame_index=request.frame_index, fps=request.fps
        )
        output.save(request.output_path.value)
        return request.output_path

    def compose_cursor_frame(self, request: DebugCursorFrameRequestVO) -> FilePath:
        """Composite one cursor overlay onto the backdrop and save it."""
        output = checkerboard(request.output_size)
        if request.cursor_path is not None:
            overlay_path = Path(request.cursor_path.value)
            # The interaction overlay is normally held in the in-memory texture
            # registry, not on disk (review/3 BE-001): resolve it from the
            # registry first, fall back to the file, then fail loudly.
            overlay = peek_texture(str(overlay_path))
            if overlay is None and overlay_path.is_file():
                overlay = Image.open(overlay_path).convert("RGBA")
            if overlay is None:
                if overlay_path.is_file():
                    raise ValueError(
                        f"Cursor overlay not resolvable at {overlay_path}"
                    )
                print(
                    f"WARNING: cursor overlay {overlay_path} is missing and not "
                    "in the texture registry; compositing with no overlay"
                )
            else:
                output.alpha_composite(overlay)
        output.save(request.output_path.value)
        return request.output_path

    # ─── Block 3: Module Helpers ───
    def __repr__(self) -> str:
        return "CapabilitiesDebugInspection()"


__all__ = ["CapabilitiesDebugInspection"]
