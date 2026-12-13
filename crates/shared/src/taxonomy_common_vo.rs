//! Cross-module common primitive value objects.

use std::fmt;
use std::path::{Path, PathBuf};
use std::str::FromStr;

use serde::{Deserialize, Serialize};

/// Universally unique identifier value object.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct Uuid {
    /// Underlying UUID v4 value.
    pub value: uuid::Uuid,
}

impl Uuid {
    /// Generate a fresh random UUID v4 value object.
    #[must_use]
    pub fn new() -> Self {
        Self {
            value: uuid::Uuid::new_v4(),
        }
    }

    /// Wrap an existing `uuid::Uuid`.
    #[must_use]
    pub const fn from_uuid(value: uuid::Uuid) -> Self {
        Self { value }
    }
}

impl Default for Uuid {
    fn default() -> Self {
        Self::new()
    }
}

impl fmt::Display for Uuid {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.value)
    }
}

/// Filesystem path value object.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct FilePath {
    /// Path string.
    pub value: String,
}

impl FilePath {
    /// Construct a `FilePath` from any string-like value.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for FilePath {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

impl From<&str> for FilePath {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for FilePath {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

impl From<PathBuf> for FilePath {
    fn from(value: PathBuf) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl From<&Path> for FilePath {
    fn from(value: &Path) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl AsRef<Path> for FilePath {
    fn as_ref(&self) -> &Path {
        Path::new(&self.value)
    }
}

/// Time duration in seconds.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Duration {
    /// Duration in seconds.
    pub seconds: f64,
}

impl Duration {
    /// Construct a `Duration` in seconds.
    #[must_use]
    pub const fn from_seconds(seconds: f64) -> Self {
        Self { seconds }
    }
}

/// Number of total frames.
#[derive(
    Debug, Clone, Copy, Default, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize,
)]
pub struct FrameCount {
    /// Frame count value.
    pub value: u64,
}

impl FrameCount {
    /// Construct a `FrameCount`.
    #[must_use]
    pub const fn new(value: u64) -> Self {
        Self { value }
    }
}

/// Frames per second configuration.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct FrameRate {
    /// Frames per second.
    pub fps: f64,
}

impl FrameRate {
    /// Construct a `FrameRate`.
    #[must_use]
    pub const fn new(fps: f64) -> Self {
        Self { fps }
    }
}

impl Default for FrameRate {
    fn default() -> Self {
        Self { fps: 30.0 }
    }
}

/// Two-dimensional rectangle geometry.
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
pub struct Rect2D {
    /// Left coordinate.
    pub x: f64,
    /// Top coordinate.
    pub y: f64,
    /// Rectangle width.
    pub width: f64,
    /// Rectangle height.
    pub height: f64,
}

/// Spatial bounds of a layer or region within the canvas.
#[derive(Debug, Clone, Copy, Default, PartialEq, Serialize, Deserialize)]
pub struct Bounds {
    /// Left coordinate.
    pub x: f64,
    /// Top coordinate.
    pub y: f64,
    /// Width in canvas units.
    pub width: f64,
    /// Height in canvas units.
    pub height: f64,
    /// Rotation angle in degrees.
    pub angle_degrees: f64,
}

impl Bounds {
    /// Return the planar area (`width * height`).
    #[must_use]
    pub fn area(&self) -> f64 {
        self.width * self.height
    }
}

/// Photoshop layer blend modes.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum BlendMode {
    /// Standard alpha compositing.
    #[default]
    Normal,
    /// Stochastic pixel dissolve.
    Dissolve,
    /// Darken blend mode.
    Darken,
    /// Multiply blend mode.
    Multiply,
    /// Color burn blend mode.
    ColorBurn,
    /// Linear burn blend mode.
    LinearBurn,
    /// Lighten blend mode.
    Lighten,
    /// Screen blend mode.
    Screen,
    /// Color dodge blend mode.
    ColorDodge,
    /// Linear dodge blend mode.
    LinearDodge,
    /// Overlay blend mode.
    Overlay,
    /// Soft light blend mode.
    SoftLight,
    /// Hard light blend mode.
    HardLight,
    /// Vivid light blend mode.
    VividLight,
    /// Difference blend mode.
    Difference,
    /// Exclusion blend mode.
    Exclusion,
    /// Hue blend mode.
    Hue,
    /// Saturation blend mode.
    Saturation,
    /// Color blend mode.
    Color,
    /// Luminosity blend mode.
    Luminosity,
}

impl BlendMode {
    /// Return the canonical snake_case string name for this blend mode.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::Normal => "normal",
            Self::Dissolve => "dissolve",
            Self::Darken => "darken",
            Self::Multiply => "multiply",
            Self::ColorBurn => "color_burn",
            Self::LinearBurn => "linear_burn",
            Self::Lighten => "lighten",
            Self::Screen => "screen",
            Self::ColorDodge => "color_dodge",
            Self::LinearDodge => "linear_dodge",
            Self::Overlay => "overlay",
            Self::SoftLight => "soft_light",
            Self::HardLight => "hard_light",
            Self::VividLight => "vivid_light",
            Self::Difference => "difference",
            Self::Exclusion => "exclusion",
            Self::Hue => "hue",
            Self::Saturation => "saturation",
            Self::Color => "color",
            Self::Luminosity => "luminosity",
        }
    }
}

impl fmt::Display for BlendMode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

impl FromStr for BlendMode {
    type Err = String;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s.trim().to_ascii_lowercase().as_str() {
            "normal" => Ok(Self::Normal),
            "dissolve" => Ok(Self::Dissolve),
            "darken" => Ok(Self::Darken),
            "multiply" => Ok(Self::Multiply),
            "color_burn" => Ok(Self::ColorBurn),
            "linear_burn" => Ok(Self::LinearBurn),
            "lighten" => Ok(Self::Lighten),
            "screen" => Ok(Self::Screen),
            "color_dodge" => Ok(Self::ColorDodge),
            "linear_dodge" => Ok(Self::LinearDodge),
            "overlay" => Ok(Self::Overlay),
            "soft_light" => Ok(Self::SoftLight),
            "hard_light" => Ok(Self::HardLight),
            "vivid_light" => Ok(Self::VividLight),
            "difference" => Ok(Self::Difference),
            "exclusion" => Ok(Self::Exclusion),
            "hue" => Ok(Self::Hue),
            "saturation" => Ok(Self::Saturation),
            "color" => Ok(Self::Color),
            "luminosity" => Ok(Self::Luminosity),
            other => Err(format!("unknown blend mode: {other}")),
        }
    }
}

/// Visual opacity scalar between `0.0` and `1.0`.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Opacity {
    /// Opacity scalar in `[0.0, 1.0]`.
    pub value: f64,
}

impl Opacity {
    /// Construct an `Opacity` value.
    #[must_use]
    pub const fn new(value: f64) -> Self {
        Self { value }
    }

    /// Return full (`1.0`) opacity.
    #[must_use]
    pub const fn full() -> Self {
        Self { value: 1.0 }
    }
}

impl Default for Opacity {
    fn default() -> Self {
        Self::full()
    }
}

/// Opaque restoration token returned when binding a request correlation ID.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RequestIdToken {
    /// Previous request identifier to restore on reset.
    pub previous: String,
    /// Bound request identifier.
    pub current: String,
}

/// RAII guard that automatically restores the previous thread-local request ID on drop.
#[derive(Debug)]
pub struct RequestIdGuard {
    token: Option<RequestIdToken>,
    restore: fn(RequestIdToken),
}

impl RequestIdGuard {
    /// Wrap a `RequestIdToken` with its restoration callback.
    #[must_use]
    pub fn new(token: RequestIdToken, restore: fn(RequestIdToken)) -> Self {
        Self {
            token: Some(token),
            restore,
        }
    }

    /// Return the request identifier currently bound by this guard.
    #[must_use]
    pub fn current(&self) -> &str {
        self.token
            .as_ref()
            .map(|token| token.current.as_str())
            .unwrap_or_default()
    }
}

impl Drop for RequestIdGuard {
    fn drop(&mut self) {
        if let Some(token) = self.token.take() {
            (self.restore)(token);
        }
    }
}

/// Domain error message value object used by error envelopes (AES401).
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct ErrorMessage {
    /// Diagnostic error message text.
    pub value: String,
}

impl ErrorMessage {
    /// Construct an `ErrorMessage` from any string-like value.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for ErrorMessage {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

impl From<&str> for ErrorMessage {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for ErrorMessage {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}
