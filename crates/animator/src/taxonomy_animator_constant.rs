//! Animator domain constants (taxonomy layer).

// --- Bezier / Path ---
pub const PATH_MARGIN: f64 = 80.0;

// --- Brush ---
pub const BRUSH_SIZE_BASE: f64 = 10.0;
pub const BRUSH_SIZE_PROGRESS_SCALE: f64 = 10.0;
pub const BRUSH_WOBBLE_RATIO: f64 = 0.018;
pub const BRUSH_SIZE_PULSE_RATIO: f64 = 0.12;

// --- Opacity ---
pub const OPACITY_FULL: f64 = 1.0;
pub const LEADIN_FRAME_OPACITY: f64 = 1.0;

// --- Background fade (shot-boundary crossfade) ---
pub const BG_FADE_OPACITY: f64 = 0.05;
pub const BG_FADE_SPAN: i64 = 3;
pub const BG_FADE_ENABLED: bool = false;

// --- Drag Path Geometry ---
pub const DRAG_ARC_DISTANCE_RATIO: f64 = 0.1;
pub const DRAG_MIN_SANITIZED_DIMENSION: f64 = 1.0;
pub const DRAG_SETTLE_PORTION: f64 = 0.18;
pub const DRAG_OVERSHOOT_RATIO: f64 = 0.012;
pub const DRAG_OFFSCREEN_MIN_DISTANCE: f64 = 1750.0;
pub const DRAG_OFFSCREEN_SCALE_FACTOR: f64 = 2.2;

// --- Frame Ranges ---
pub const MIN_REVEAL_FRAME_SPAN: i64 = 1;

// --- Animation Types ---
pub const ANIMATION_TYPE_BRUSH: &str = "brush";
pub const ANIMATION_TYPE_DRAG: &str = "drag";
pub const ANIMATION_TYPE_NONE: &str = "none";
