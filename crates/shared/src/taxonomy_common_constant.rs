//! Shared cross-feature constants used by compositor, scripting, animator, and cli.

/// Application identity used for XDG directory layout and diagnostics.
pub const APP_NAME: &str = "psd-timelapse";

/// Default portrait canvas width in pixels.
pub const DEFAULT_WIDTH: u32 = 1080;

/// Default portrait canvas height in pixels.
pub const DEFAULT_HEIGHT: u32 = 1920;

/// Certified locked output size `(width, height)`, composed from DEFAULT_WIDTH/DEFAULT_HEIGHT.
pub const DEFAULT_OUTPUT_SIZE: (u32, u32) = (DEFAULT_WIDTH, DEFAULT_HEIGHT);

/// Default floating-point frame rate (frames per second).
pub const DEFAULT_FRAME_RATE: f64 = 30.0;

/// Default video encoder preset name.
pub const DEFAULT_ENCODER_PRESET: &str = "veryfast";

/// Default video codec identifier.
pub const DEFAULT_VIDEO_CODEC: &str = "libx264";

/// Matte width relative to the PSD layer's dimension across the sweep.
pub const BRUSH_MATTE_CROSS_SCALE: f64 = 1.2;
/// Footage width relative to the swept layer so the inner ring clears the design.
pub const BRUSH_RING_CROSS_SCALE: f64 = 1.44;
