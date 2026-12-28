//! Animator domain constants (taxonomy layer).

// --- Bezier / Path ---
pub const PATH_MARGIN: f64 = 80.0;

// --- Brush ---
pub const BRUSH_ASSET_SIZE_PX: f64 = 2000.0;
pub const BRUSH_SIZE_BASE: f64 = 10.0;
pub const BRUSH_SIZE_PROGRESS_SCALE: f64 = 10.0;
pub const BRUSH_WOBBLE_RATIO: f64 = 0.018;
/// Extra travel before and after the design, relative to the sweep length.
pub const BRUSH_SWEEP_OVERSHOOT_RATIO: f64 = 0.2;
/// Allow for the ring's radius when the sweep and cross-axis lengths are close.
pub const BRUSH_RING_CLEARANCE_RATIO: f64 = 0.67;
pub const BRUSH_SIZE_PULSE_RATIO: f64 = 0.12;

// --- Opacity ---
pub const OPACITY_FULL: f64 = 1.0;
pub const LEADIN_FRAME_OPACITY: f64 = 1.0;

// --- Drag Path Geometry ---
/// Legacy drag camera travel limit, in PSD pixels.
pub const DRAG_CAMERA_MAX_TRAVEL: f32 = 200.0;

/// Fraction of a drag path that the camera follows nearest its destination.
pub const DRAG_CAMERA_FOLLOW_FRACTION: f32 = 0.2;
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

// --- Canvas/Camera projection (moved from compositor) ---
/// Canonical animator width (px) — used for scene-to-output scaling.
pub const CANONICAL_ANIMATOR_WIDTH: f32 =
    psd_shared::taxonomy_common_constant::DEFAULT_WIDTH as f32;
/// Canonical animator height (px) — used for scene-to-output scaling.
pub const CANONICAL_ANIMATOR_HEIGHT: f32 =
    psd_shared::taxonomy_common_constant::DEFAULT_HEIGHT as f32;
/// Safe-zone fit factor (0.92).
pub const SAFE_ZONE_FIT_FACTOR: f32 = 0.92;
/// Document-safe inset in pixels.
pub const DOCUMENT_SAFE_INSET_PX: usize = 12;
/// Default camera distance in world units.
pub const DEFAULT_CAMERA_DISTANCE: f32 = 1000.0;
/// Distance for a full-canvas overview with padding under EffectCraft's camera optics.
pub(crate) const OVERVIEW_CAMERA_DISTANCE: f32 =
    psd_shared::taxonomy_common_constant::STAGE_CAMERA_LENS_PX
        + psd_shared::taxonomy_common_constant::STAGE_CAMERA_LENS_PX / 20.0
        - psd_shared::taxonomy_common_constant::STAGE_CAMERA_LOCAL_DISTANCE;
/// Scene depth step between planes.
pub const SCENE_DEPTH_STEP: f32 = 1.0;
/// Sensor height in millimetres (full-frame 36 mm).
pub const SENSOR_HEIGHT_MM: f32 = 36.0;
/// Default focal length (mm).
pub const DEFAULT_FOCAL_LENGTH: f32 = psd_shared::taxonomy_common_constant::STAGE_CAMERA_LENS_PX
    * SENSOR_HEIGHT_MM
    / CANONICAL_ANIMATOR_HEIGHT;
/// Message emitted when an output size is not positive.
pub const OUTPUT_SIZE_ERROR: &str = "Output size must be positive";
/// Canvas centre x (shared constant re-export).
pub const CANVAS_CENTER_X: f32 = CANONICAL_ANIMATOR_WIDTH / 2.0;
/// Canvas centre y (shared constant re-export).
pub const CANVAS_CENTER_Y: f32 = CANONICAL_ANIMATOR_HEIGHT / 2.0;
/// Camera zoom minimum.
pub const CAMERA_ZOOM_MIN: f32 = 1.0;
/// Camera zoom maximum.
pub const CAMERA_ZOOM_MAX: f32 = 3.2;
/// Outro camera lead frames.
pub const OUTRO_CAMERA_LEAD_FRAMES: usize = 18;
/// Outro camera settle frames.
pub const OUTRO_CAMERA_SETTLE_FRAMES: usize = 54;
/// Outro camera residual zoom retained at the overview.
pub const OUTRO_CAMERA_RESIDUAL_ZOOM: f32 = 0.035;
/// Outro camera residual drift cap.
pub const OUTRO_CAMERA_DRIFT_MAX: f32 = 24.0;
/// Camera follow-through lag in frames.
pub const CAMERA_FOLLOW_THROUGH_FRAMES: usize = 0;
/// Per-layer zoom base for the tracking focus distance.
pub const CAMERA_ZOOM_BASE: f32 = 2.5;
/// Relative-size reference feeding the per-layer zoom gain.
pub const CAMERA_ZOOM_REL_SIZE_REF: f32 = 0.5;
/// Span of the relative-size zoom gain.
pub const CAMERA_ZOOM_REL_SIZE_SPAN: f32 = 0.7;
/// Outro drift gain applied to the scene-centre offset (x).
pub const OUTRO_DRIFT_GAIN_X: f32 = 0.06;
/// Outro drift gain applied to the scene-centre offset (y).
pub const OUTRO_DRIFT_GAIN_Y: f32 = 0.04;
/// Fallback nudge multiplier of the drift cap (x).
pub const OUTRO_DRIFT_FALLBACK_RATIO_X: f32 = 0.35;
/// Fallback nudge multiplier of the drift cap (y).
pub const OUTRO_DRIFT_FALLBACK_RATIO_Y: f32 = 0.2;
/// Critically-damped spring response used for intro/transition blends.
pub const SPRING_RESPONSE: f32 = 6.0;
/// Named transition window (frames) passed into layer-transition blending.
pub const TRANSITION_FRAME_SPAN: usize = 15;
/// Extra frames added to the transition span before clamping.
pub const TRANSITION_EXTRA_FRAMES: usize = 9;
/// Minimum directed transition window (frames).
pub const TRANSITION_MIN_FRAMES: usize = 12;
