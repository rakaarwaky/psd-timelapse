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

// --- Canvas/Camera projection (moved from compositor) ---
/// Canonical animator width (px) — used for scene-to-output scaling.
pub const CANONICAL_ANIMATOR_WIDTH: f32 = 1920.0;
/// Canonical animator height (px) — used for scene-to-output scaling.
pub const CANONICAL_ANIMATOR_HEIGHT: f32 = 1080.0;
/// Safe-zone fit factor (0.92).
pub const SAFE_ZONE_FIT_FACTOR: f32 = 0.92;
/// Document-safe inset in pixels.
pub const DOCUMENT_SAFE_INSET_PX: usize = 12;
/// Default camera distance (world units).
pub const DEFAULT_CAMERA_DISTANCE: f32 = 1800.0;
/// Scene depth step between planes.
pub const SCENE_DEPTH_STEP: f32 = 1.0;
/// Sensor height in millimetres (full-frame 36 mm).
pub const SENSOR_HEIGHT_MM: f32 = 36.0;
/// Default focal length (mm).
pub const DEFAULT_FOCAL_LENGTH: f32 = 52.0;
/// Message emitted when an output size is not positive.
pub const OUTPUT_SIZE_ERROR: &str = "Output size must be positive";
/// Canvas centre x (shared constant re-export).
pub const CANVAS_CENTER_X: f32 = 540.0;
/// Canvas centre y (shared constant re-export).
pub const CANVAS_CENTER_Y: f32 = 960.0;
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
/// Maximum zoom allowed while tracking a layer: the layer's diagonal must fit
/// the visible frame with this margin so the camera never crops the tracked
/// layer out of view (the brush reveal / drag stroke stays highlighted).
pub const CAMERA_TRACK_ZOOM_FIT_MARGIN: f32 = 1.35;
/// Camera follow-through lag in frames.
pub const CAMERA_FOLLOW_THROUGH_FRAMES: usize = 3;
