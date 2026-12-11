# PURPOSE: Animator domain constants (taxonomy layer).

from modules.shared.src.taxonomy_common_constant import (
    CANVAS_CENTER_X as _CANVAS_CENTER_X,
)
from modules.shared.src.taxonomy_common_constant import (
    CANVAS_CENTER_Y as _CANVAS_CENTER_Y,
)
from modules.shared.src.taxonomy_common_constant import (
    DEFAULT_FPS as _DEFAULT_FPS,
)

# --- Canvas Center (1920x1080) ---
CANVAS_CENTER_X = _CANVAS_CENTER_X
CANVAS_CENTER_Y = _CANVAS_CENTER_Y

# --- Animation Timing ---
DEFAULT_FPS = _DEFAULT_FPS

# --- Bezier / Path ---
PATH_MARGIN = 80

# --- Brush ---
BRUSH_SIZE_BASE = 10.0
BRUSH_SIZE_PROGRESS_SCALE = 10.0
# Automatic organic stroke treatment; intentionally not user-configurable.
BRUSH_WOBBLE_RATIO = 0.018
BRUSH_SIZE_PULSE_RATIO = 0.12

# --- Opacity ---
OPACITY_FULL = 1.0
# Opacity of the first on-screen frame of a brush or drag reveal. A hard
# 0 -> 1.0 flash on a single frame is the "spawn flash" the user perceives
# as a sharp glitch at every shot boundary. Dimming the first frame to 0.25
# lets the artwork ease in from a dim state instead of popping bright; the
# bg-fade on the persistent background layer covers the remaining dark
# crossfade around each boundary.
REVEAL_FIRST_FRAME_OPACITY = 0.25

# ── Background fade (shot-boundary crossfade) ──
# When a persistent background layer (animation_type: none, spanning the whole
# video) sits behind animated artwork, the frame where the next shot's light
# artwork first appears is a hard 1-frame pop: the previous shot's artwork is
# gone, the new shot's artwork has just landed, and the light document-canvas
# and screen-blend FX layers are all at full strength, so the boundary frame
# flashes bright for a single frame.  A brief opacity dip centred on each shot
# boundary turns that pop into a smooth crossfade-to-dark.
#
# BG_FADE_OPACITY is the opacity at the dip centre (the frame where the next
# shot's artwork first appears).  It is intentionally near-zero so the boundary
# frame reads as a dark crossfade rather than a dimmed bright one: a 0.35 dip
# leaves the light canvas + screen-blend layers bright enough to still flash.
# BG_FADE_SPAN is the number of frames on either side of the centre over which
# opacity eases back to 1.0.  3 frames (~0.1 s at 30 fps) is short enough to
# read as a soft transition rather than a dim pulse.
BG_FADE_OPACITY = 0.05
BG_FADE_SPAN = 3

# ── Background fade (shot-boundary crossfade) ──
# When a persistent background layer (animation_type: none, spanning the whole
# video) sits behind animated artwork, the 1-frame hard pop at each shot start
# is visible as a UI-mockup texture flicker.  A brief opacity dip centred on
# each shot boundary turns that pop into a smooth crossfade.
#
# BG_FADE_OPACITY is the opacity at the dip centre (the frame where artwork
# first appears).  BG_FADE_SPAN is the number of frames on either side of the
# centre over which opacity eases back to 1.0.  3 frames (~0.1 s at 30 fps)
# is short enough to read as a soft transition rather than a dim pulse.
BG_FADE_OPACITY = 0.35
BG_FADE_SPAN = 3

# ── Silk Easing (bezier controls) ──
SILK_EASE_LOW_CONTROL = 0.45
SILK_EASE_HIGH_CONTROL = 0.15
SILK_EASE_RETURN_LOW_CONTROL = 0.05
SILK_EASE_RETURN_HIGH_CONTROL = 1.0
SILK_EASE_BISECTION_ITERATIONS = 16

# ── Drag Path Geometry ──
# Diagonal source directions do not receive arc deflection; they follow the linear path.
DRAG_ARC_DISTANCE_RATIO = 0.1
DRAG_MIN_SANITIZED_DIMENSION = 1.0
# AN-03: reserve the final part of a drag for a restrained overshoot-and-settle.
# The displacement is relative to the full travel vector and deliberately small
# so typography and logos retain their visual integrity.
DRAG_SETTLE_PORTION = 0.18
DRAG_OVERSHOOT_RATIO = 0.012

# The point a dragged layer starts from, off-screen. It is the larger of an
# absolute floor and a layer-sized multiple, so a small layer still begins well
# outside the frame and a layer larger than the frame begins past its own
# extent. Animator FR-001.
DRAG_OFFSCREEN_MIN_DISTANCE = 1750.0
DRAG_OFFSCREEN_SCALE_FACTOR = 2.2

# ── Frame Ranges ──
MIN_REVEAL_FRAME_SPAN = 1

# ── Animation Types ──
ANIMATION_TYPE_BRUSH = "brush"
ANIMATION_TYPE_DRAG = "drag"
ANIMATION_TYPE_NONE = "none"
KNOWN_ANIMATION_TYPES = (
    ANIMATION_TYPE_BRUSH,
    ANIMATION_TYPE_DRAG,
    ANIMATION_TYPE_NONE,
)
