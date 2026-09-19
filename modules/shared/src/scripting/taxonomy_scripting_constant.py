from modules.shared.src.common.taxonomy_common_constant import (
    DEFAULT_FRAME_RATE,
    DEFAULT_HEIGHT,
    DEFAULT_WIDTH,
)

FPS = DEFAULT_FRAME_RATE
BRUSH_DURATION = 2.5
DRAG_DURATION = 3.0
CLIP_MASK_DURATION_SECONDS = 0.5
# Shot-transition hold: after an animated layer's reveal + clip-mask hold, the
# finished design stays on screen for this long before the camera moves to the
# next shot (FR-003). Only inserted between two animated layers; the final
# reveal runs straight into the end-of-video zoom-out.
HOLD_AFTER_REVEAL_SECONDS = 1.0
# Still opening/closing beats (FR-003): the video opens on a static
# full-product view for INTRO_DURATION, then the camera glides (zoom-in)
# into the first shot's framing over INTRO_ZOOM_DURATION; after the final
# zoom-out it holds the finished frame for OUTRO_DURATION so viewers have
# time to take the result in.
INTRO_DURATION = 0.2
INTRO_ZOOM_DURATION = 1.0
OUTRO_DURATION = 2.0
HORIZONTAL_ASPECT_RATIO_THRESHOLD = 2.0
VERTICAL_ASPECT_RATIO_THRESHOLD = 1.0 / 2.0
# A layer is considered "diagonal" (and thus not a clean BRUSH axis) when its
# oriented major-axis angle is within this many degrees of 45° or 135°.
DIAGONAL_ANGLE_TOLERANCE = 22.5
VIDEO_WIDTH = DEFAULT_WIDTH
VIDEO_HEIGHT = DEFAULT_HEIGHT
DEFAULT_FPS = DEFAULT_FRAME_RATE
# Per-layer raster budget: a layer whose bounding box exceeds this many pixels
# is degraded (alpha None, axis-aligned bbox only) instead of being
# rasterized, capping the memory a single pathologically large layer can
# pull into the process (S2/R-1, security).
MAX_LAYER_RASTER_PIXELS = 64_000_000

__all__ = [
    "BRUSH_DURATION",
    "CLIP_MASK_DURATION_SECONDS",
    "DEFAULT_FPS",
    "DRAG_DURATION",
    "FPS",
    "HOLD_AFTER_REVEAL_SECONDS",
    "HORIZONTAL_ASPECT_RATIO_THRESHOLD",
    "INTRO_DURATION",
    "INTRO_ZOOM_DURATION",
    "MAX_LAYER_RASTER_PIXELS",
    "OUTRO_DURATION",
    "VIDEO_HEIGHT",
    "VIDEO_WIDTH",
]
