//! Constants for the Scripting domain (durations, thresholds, raster budgets).

use psd_shared::taxonomy_common_constant::DEFAULT_FRAME_RATE;

/// Single playback-speed knob: each duration constant below is divided by
/// this factor (2.0 = 2x faster video). Must be > 0.
pub const TIMELINE_SPEED_FACTOR: f64 = 2.0;

const _: () = assert!(
    TIMELINE_SPEED_FACTOR > 0.0,
    "TIMELINE_SPEED_FACTOR must be > 0"
);

/// Reveal duration in seconds for `BRUSH` layers.
pub const BRUSH_DURATION: f64 = 2.5 / TIMELINE_SPEED_FACTOR;

/// Reveal duration in seconds for `DRAG` layers.
pub const DRAG_DURATION: f64 = 3.0 / TIMELINE_SPEED_FACTOR;

/// Post-reveal silhouette clip-mask hold in seconds.
pub const CLIP_MASK_DURATION_SECONDS: f64 = 0.5 / TIMELINE_SPEED_FACTOR;

/// Shot-transition hold inserted between two animated layers (FR-SCRIPTING-003).
pub const HOLD_AFTER_REVEAL_SECONDS: f64 = 1.0 / TIMELINE_SPEED_FACTOR;

/// Initial static full-product beat in seconds (FR-SCRIPTING-003).
pub const INTRO_DURATION: f64 = 0.2 / TIMELINE_SPEED_FACTOR;

/// Camera zoom-in glide from full-product overview into the first shot in seconds.
pub const INTRO_ZOOM_DURATION: f64 = 1.0 / TIMELINE_SPEED_FACTOR;

/// Final static hold after the end-of-video zoom-out in seconds.
pub const OUTRO_DURATION: f64 = 2.0 / TIMELINE_SPEED_FACTOR;

/// Minimum width/height ratio classified as horizontal elongated artwork.
pub const HORIZONTAL_ASPECT_RATIO_THRESHOLD: f64 = 2.0;

/// Maximum width/height ratio classified as vertical elongated artwork.
pub const VERTICAL_ASPECT_RATIO_THRESHOLD: f64 = 1.0 / 2.0;

/// Degrees around 45° / 135° considered diagonal (not a clean cardinal axis).
pub const DIAGONAL_ANGLE_TOLERANCE: f64 = 22.5;

/// Default frame rate for scripting timelines.
pub const DEFAULT_FPS: f64 = DEFAULT_FRAME_RATE;

/// Per-layer raster pixel budget before degrading alpha analysis to axis-aligned bbox.
pub const MAX_LAYER_RASTER_PIXELS: i64 = 64_000_000;

/// Maximum number of parsed `PsdFile` documents retained in the adapter cache.
pub const PSD_OBJECT_CACHE_MAX_SIZE: usize = 16;

/// Maximum accepted PSD input file size in bytes (512 MiB). Inputs larger than
/// this fail fast with an actionable error before the full read/decode, so a
/// hostile/corrupt giant file cannot exhaust memory (BE-S4-002).
pub const MAX_PSD_FILE_BYTES: u64 = 512 * 1024 * 1024;

/// Total byte budget for the adapter's decoded-document cache (256 MiB). The
/// cache evicts oldest entries by total bytes, not just count, so 16 large
/// documents cannot exhaust memory on the 4-core CI runner (BE-S4-002).
pub const PSD_OBJECT_CACHE_MAX_BYTES: u64 = 256 * 1024 * 1024;
