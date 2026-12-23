//! Domain constants for the Compositor feature.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_constant.py`. Note that
//! `PROGRESS_REPORT_INTERVAL` lives here (not in `render`) per §5 step 4 — it
//! was re-homed from `modules/renderer/src/taxonomy_renderer_constant.py:10`.

/// Memory budget (MB) for one extraction run.
pub const DEFAULT_MEMORY_LIMIT_MB: usize = 2048;
/// Maximum decoded-byte budget for one PSD extraction.
pub const PSD_EXTRACTION_MAX_BYTES: usize = DEFAULT_MEMORY_LIMIT_MB * 1024 * 1024;
/// Default output width (px).
pub const DEFAULT_WIDTH: usize = 1080;
/// Default output height (px).
pub const DEFAULT_HEIGHT: usize = 1920;
/// Canonical animator width (px).
pub const CANONICAL_ANIMATOR_WIDTH: f32 = 1920.0;
/// Canonical animator height (px).
pub const CANONICAL_ANIMATOR_HEIGHT: f32 = 1080.0;
/// Canvas centre x (shared constant re-export).
pub const CANVAS_CENTER_X: f32 = 540.0;
/// Canvas centre y (shared constant re-export).
pub const CANVAS_CENTER_Y: f32 = 960.0;
/// Default frames per second.
pub const DEFAULT_FPS: f32 = 30.0;
/// Safe-zone fit factor (0.92).
pub const SAFE_ZONE_FIT_FACTOR: f32 = 0.92;
/// Safe-zone margin in pixels.
pub const SAFE_ZONE_MARGIN_PX: usize = 24;
/// Safe-zone margin ratio (0.04).
pub const SAFE_ZONE_MARGIN_RATIO: f32 = 0.04;
/// Document-safe inset in pixels.
pub const DOCUMENT_SAFE_INSET_PX: usize = 12;
/// Default camera distance (world units).
pub const DEFAULT_CAMERA_DISTANCE: f32 = 1800.0;
/// Scene depth step between planes.
pub const SCENE_DEPTH_STEP: f32 = 1.0;
/// Document canvas plane depth.
pub const DOCUMENT_CANVAS_PLANE_Z: f32 = -100.0;
/// Sensor height in millimetres (full-frame 36 mm).
pub const SENSOR_HEIGHT_MM: f32 = 36.0;
/// Interaction plane depth.
pub const INTERACTION_PLANE_Z: f32 = 100.0;
/// Default focal length (mm).
pub const DEFAULT_FOCAL_LENGTH: f32 = 52.0;
/// Camera pan bound.
pub const CAMERA_PAN_BOUND: f32 = 600.0;
/// Camera zoom minimum.
pub const CAMERA_ZOOM_MIN: f32 = 1.0;
/// Camera zoom maximum.
pub const CAMERA_ZOOM_MAX: f32 = 3.2;
/// Outro camera lead frames — begin pull-back before the final action ends.
pub const OUTRO_CAMERA_LEAD_FRAMES: usize = 18;
/// Outro camera settle frames.
pub const OUTRO_CAMERA_SETTLE_FRAMES: usize = 54;
/// Outro camera residual zoom retained at the overview.
pub const OUTRO_CAMERA_RESIDUAL_ZOOM: f32 = 0.035;
/// Outro camera residual drift cap.
pub const OUTRO_CAMERA_DRIFT_MAX: f32 = 24.0;
/// Camera follow-through lag in frames.
pub const CAMERA_FOLLOW_THROUGH_FRAMES: usize = 3;
/// Cursor follow-through lag in frames.
pub const CURSOR_FOLLOW_THROUGH_FRAMES: usize = 2;
/// Cursor follow-through strength (lag fraction retained).
pub const CURSOR_FOLLOW_THROUGH_STRENGTH: f32 = 0.35;
/// Debug tile size (px).
pub const TILE_SIZE: usize = 32;
/// Safe-area grid divisions.
pub const SAFE_GRID_DIVISIONS: usize = 4;
/// Brush object radius scale relative to the target.
pub const BRUSH_OBJECT_RADIUS_SCALE: f32 = 0.28;
/// Normalization factor applied to every brush-overlay scale keyframe
/// (`transform/scale` percentages of the imported `brush.png` footage item).
///
/// `brush.png` is a 2000×2000 px master asset; the animator reports brush
/// sizes in PSD-native document pixels (lead-in 10, mid-stroke ≈ 22) and the
/// keyframe fallback uses 100%. Multiplied straight by the document fit
/// scale these produce a 300–1440 px overlay that dwarfs the swept footage.
/// Multiplying every scale by this factor normalizes the overlay to roughly
/// 1.3× the swept layer's cross-axis in composition space (1440→115 px at the
/// 0.72 fit, 22-unit sizes → ≈ 126 px), a sensible ring around the footage.
pub const BRUSH_OVERLAY_NORMALIZE: f64 = 0.08;
/// Minimum brush radius (px).
pub const BRUSH_MIN_RADIUS: f32 = 8.0;
/// Mouse pointer sprite size (px).
pub const MOUSE_POINTER_SIZE: usize = 96;
/// Mouse pointer hotspot inside [`MOUSE_POINTER_SIZE`] tile (px).
pub const MOUSE_POINTER_HOTSPOT: (usize, usize) = (4, 5);
/// Texture store entry limit.
pub const TEXTURE_STORE_LIMIT: usize = 512;
/// Texture store byte ceiling (128 MiB).
pub const TEXTURE_STORE_MAX_BYTES: usize = 128 * 1024 * 1024;
/// Reveal axis key for the y sweep.
pub const REVEAL_AXIS_Y: &str = "y";
/// Reveal axis key for the x sweep.
pub const REVEAL_AXIS_X: &str = "x";
/// Silhouette cache entry limit.
pub const SILHOUETTE_CACHE_LIMIT: usize = 32;
/// Brush-reveal cache entry limit.
pub const REVEAL_CACHE_LIMIT: usize = 512;
/// Brush-reveal cache byte ceiling (128 MiB).
pub const REVEAL_CACHE_MAX_BYTES: usize = 128 * 1024 * 1024;
/// Silhouette cache byte ceiling (32 MiB).
pub const SILHOUETTE_CACHE_MAX_BYTES: usize = 32 * 1024 * 1024;
/// Painted document canvas colour (RGBA).
pub const CANVAS_COLOR: [u8; 4] = [83, 83, 83, 255];
/// Panel colour (RGBA).
pub const PANEL_COLOR: [u8; 4] = [0, 0, 0, 255];
/// Default background name.
pub const DEFAULT_BACKGROUND: &str = "black";
/// Debug plate fill (RGBA).
pub const DEBUG_PLATE_FILL: [u8; 4] = [38, 38, 38, 230];
/// Debug ink (RGBA).
pub const DEBUG_INK: [u8; 4] = [224, 224, 224, 255];
/// Debug soft ink (RGBA).
pub const DEBUG_INK_SOFT: [u8; 4] = [224, 224, 224, 220];
/// Debug output border width (px).
pub const DEBUG_OUTPUT_BORDER_WIDTH: usize = 8;
/// Debug sheet backdrop (RGBA).
pub const DEBUG_SHEET_BACKDROP: [u8; 4] = [38, 38, 38, 255];
/// Debug checker light (RGBA).
pub const DEBUG_CHECKER_LIGHT: [u8; 4] = [220, 220, 220, 255];
/// Debug checker dark (RGBA).
pub const DEBUG_CHECKER_DARK: [u8; 4] = [185, 185, 185, 255];
/// Debug safe-area line colour (RGBA).
pub const DEBUG_SAFE_AREA_LINE: [u8; 4] = [40, 220, 120, 255];
/// Debug safe-area grid colour (RGBA).
pub const DEBUG_SAFE_AREA_GRID: [u8; 4] = [40, 150, 220, 220];
/// Debug centre-cross colour (RGBA).
pub const DEBUG_CENTER_CROSS: [u8; 4] = [235, 35, 45, 255];
/// Message emitted when an output size is not positive.
pub const OUTPUT_SIZE_ERROR: &str = "Output size must be positive";
/// Frame-interval between progress reports while streaming.
/// Re-homed from `render` per §5 step 4 (`PROGRESS_REPORT_INTERVAL = 10`).
pub const PROGRESS_REPORT_INTERVAL: usize = 10;
/// Cap on the perspective-coefficient memo (mirrors the Python
/// `PERSPECTIVE_COEFF_CACHE_LIMIT = 256`).
pub const PERSPECTIVE_COEFF_CACHE_LIMIT: usize = 256;

/// Default plane center `(x, y, z)` for full-frame plane scale calculation.
pub const DEFAULT_PLANE_CENTER: (f32, f32, f32) = (0.0, 0.0, 0.0);
/// Outer brush cursor ring ink (RGBA).
pub const BRUSH_INK: [u8; 4] = [255, 255, 255, 255];
/// Inner brush cursor ring ink (RGBA).
pub const BRUSH_INNER_INK: [u8; 4] = [20, 20, 20, 255];
/// Background workspace fill for `"black"`.
pub const BACKGROUND_COLOR_BLACK: [u8; 4] = [0, 0, 0, 255];
/// Background workspace fill for `"white"`.
pub const BACKGROUND_COLOR_WHITE: [u8; 4] = [255, 255, 255, 255];
/// Background workspace fill for `"gray"`.
pub const BACKGROUND_COLOR_GRAY: [u8; 4] = [38, 38, 38, 255];
/// Debug region outline colour for `document_viewport` (RGBA).
pub const DOCUMENT_VIEWPORT_OUTLINE_COLOR: [u8; 4] = [250, 190, 20, 255];
/// Debug region outline width for `document_viewport` (px).
pub const DOCUMENT_VIEWPORT_OUTLINE_WIDTH: usize = 6;
/// The animation-type keys that texture-animate (brush, drag).
pub const ANIMATED_TEXTURE_TYPES: [&str; 2] = ["brush", "drag"];
