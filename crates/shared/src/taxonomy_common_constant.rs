//! Shared cross-feature constants used by compositor, scripting, animator, and cli.

/// Application identity used for XDG directory layout and diagnostics.
pub const APP_NAME: &str = "psd-timelapse";

/// Default portrait canvas width in pixels.
pub const DEFAULT_WIDTH: u32 = 1080;

/// Default portrait canvas height in pixels.
pub const DEFAULT_HEIGHT: u32 = 1920;

/// Default rendered output width in pixels.
pub const DEFAULT_OUTPUT_WIDTH: u32 = 1080;

/// Default rendered output height in pixels.
pub const DEFAULT_OUTPUT_HEIGHT: u32 = 1920;

/// Video stream width in pixels.
pub const VIDEO_WIDTH: u32 = 1080;

/// Video stream height in pixels.
pub const VIDEO_HEIGHT: u32 = 1920;

/// Certified locked output size `(width, height)`.
pub const DEFAULT_OUTPUT_SIZE: (u32, u32) = (DEFAULT_OUTPUT_WIDTH, DEFAULT_OUTPUT_HEIGHT);

/// Horizontal canvas center coordinate (1920x1080 reference).
pub const CANVAS_CENTER_X: f64 = 960.0;

/// Vertical canvas center coordinate (1920x1080 reference).
pub const CANVAS_CENTER_Y: f64 = 540.0;

/// Default integer frame rate (frames per second).
pub const DEFAULT_FPS: u32 = 30;

/// Default floating-point frame rate (frames per second).
pub const DEFAULT_FRAME_RATE: f64 = 30.0;

/// Floating-point frame rate alias.
pub const FPS: f64 = 30.0;
