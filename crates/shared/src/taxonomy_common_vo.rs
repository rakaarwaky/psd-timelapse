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

/// Position or direction in scene coordinates.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Vector3 {
    /// X coordinate.
    pub x: f32,
    /// Y coordinate.
    pub y: f32,
    /// Z coordinate.
    pub z: f32,
}

impl Vector3 {
    /// Construct a `Vector3`.
    #[must_use]
    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    /// Return the vector sum with `other`.
    #[must_use]
    pub fn add(&self, other: &Self) -> Self {
        Self {
            x: self.x + other.x,
            y: self.y + other.y,
            z: self.z + other.z,
        }
    }

    /// Return the difference with `other`.
    #[must_use]
    pub fn sub(&self, other: &Self) -> Self {
        Self {
            x: self.x - other.x,
            y: self.y - other.y,
            z: self.z - other.z,
        }
    }

    /// Scale by a scalar.
    #[must_use]
    pub fn scale(&self, scalar: f32) -> Self {
        Self {
            x: self.x * scalar,
            y: self.y * scalar,
            z: self.z * scalar,
        }
    }

    /// Return the Euclidean length.
    #[must_use]
    pub fn length(&self) -> f32 {
        (self.x * self.x + self.y * self.y + self.z * self.z).sqrt()
    }

    /// Linearly interpolate toward `other` by `fraction` in `[0, 1]`.
    #[must_use]
    pub fn lerp(&self, other: &Self, fraction: f32) -> Self {
        Self {
            x: self.x + (other.x - self.x) * fraction,
            y: self.y + (other.y - self.y) * fraction,
            z: self.z + (other.z - self.z) * fraction,
        }
    }

    /// Return a unit vector in the same direction, or the zero vector on a near-zero vector.
    #[must_use]
    pub fn normalize(&self) -> Self {
        let length = self.length();
        if length <= 1e-9 {
            return Self::default();
        }
        self.scale(1.0 / length)
    }

    /// Cross product with `other`.
    #[must_use]
    pub fn cross(&self, other: &Self) -> Self {
        Self {
            x: self.y * other.z - self.z * other.y,
            y: self.z * other.x - self.x * other.z,
            z: self.x * other.y - self.y * other.x,
        }
    }
}

/// Reject a size whose width and height is not strictly positive.
///
/// # Errors
///
/// Returns `Err(message)` when either dimension is zero or negative.
pub fn validate_positive_size(size: (f32, f32), message: &str) -> Result<(), String> {
    if size.0 <= 0.0 || size.1 <= 0.0 {
        return Err(message.to_owned());
    }
    Ok(())
}

/// Convert a JSON value to `f32`, returning a deterministic default on failure.
#[must_use]
pub fn as_float(value: Option<&serde_json::Value>, default: f32) -> f32 {
    match value {
        Some(serde_json::Value::Number(n)) => n.as_f64().map_or(default, |v| v as f32),
        _ => default,
    }
}

/// Strip export artifacts from a display name: ASCII control characters
/// (`0x00..=0x1F`, `0x7F`) and edge whitespace.
///
/// Preserves meaningful content (case, unicode, inner spaces); removes only
/// non-printable padding such as trailing null bytes emitted by PSD tools.
#[must_use]
pub fn sanitize_name(raw: &str) -> String {
    raw.chars()
        .filter(|&ch| {
            let code = ch as u32;
            !(code <= 0x1f || code == 0x7f)
        })
        .collect::<String>()
        .trim()
        .to_owned()
}

/// Time duration in seconds.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct Duration {
    /// Duration in seconds.
    pub seconds: f64,
}

impl Duration {
    /// Construct a [`Duration`] in seconds.
    ///
    /// Negative values are clamped to `0.0`.
    #[must_use]
    pub fn from_seconds(seconds: f64) -> Self {
        Self {
            seconds: seconds.max(0.0),
        }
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
    /// Construct a [`FrameRate`], clamping `fps` to a positive value (default
    /// [`crate::taxonomy_common_constant::DEFAULT_FRAME_RATE`] when `fps <= 0`).
    #[must_use]
    pub fn new(fps: f64) -> Self {
        Self {
            fps: if fps > 0.0 {
                fps
            } else {
                crate::taxonomy_common_constant::DEFAULT_FRAME_RATE
            },
        }
    }
}

impl Default for FrameRate {
    fn default() -> Self {
        Self {
            fps: crate::taxonomy_common_constant::DEFAULT_FRAME_RATE,
        }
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

impl From<Rect2D> for Bounds {
    /// Convert a [`Rect2D`] to a [`Bounds`] with zero rotation.
    fn from(rect: Rect2D) -> Self {
        Self {
            x: rect.x,
            y: rect.y,
            width: rect.width,
            height: rect.height,
            angle_degrees: 0.0,
        }
    }
}

impl From<Bounds> for Rect2D {
    /// Convert a [`Bounds`] to a [`Rect2D`], discarding the rotation angle.
    fn from(bounds: Bounds) -> Self {
        Self {
            x: bounds.x,
            y: bounds.y,
            width: bounds.width,
            height: bounds.height,
        }
    }
}

impl Rect2D {
    /// Construct a rectangle from four scalar fields.
    #[must_use]
    pub const fn new(x: f64, y: f64, width: f64, height: f64) -> Self {
        Self {
            x,
            y,
            width,
            height,
        }
    }

    /// Return the centre point (`x + width / 2`, `y + height / 2`).
    #[must_use]
    pub const fn center(&self) -> (f64, f64) {
        (self.x + self.width / 2.0, self.y + self.height / 2.0)
    }
}

impl Bounds {
    /// Return the planar area (`width * height`).
    #[must_use]
    pub fn area(&self) -> f64 {
        self.width * self.height
    }

    /// Return the centre point (`x + width / 2`, `y + height / 2`).
    #[must_use]
    pub const fn center(&self) -> (f64, f64) {
        (self.x + self.width / 2.0, self.y + self.height / 2.0)
    }
}

/// Photoshop layer blend modes.
///
/// Single source of truth for the snake_case manifest names, the
/// EffectCraft PascalCase `layer.setBlendMode` names, and round-trip
/// parsing: `as_str`, `effectcraft_name`, and `FromStr` are the only
/// places the strings are written.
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

    /// Return the EffectCraft `layer.setBlendMode` name (PascalCase,
    /// e.g. `ColorBurn`).
    ///
    /// This is the single home for the snake_case → PascalCase mapping;
    /// the compositor no longer re-derives it from the manifest string.
    #[must_use]
    pub const fn effectcraft_name(&self) -> &'static str {
        match self {
            Self::Normal => "Normal",
            Self::Dissolve => "Dissolve",
            Self::Darken => "Darken",
            Self::Multiply => "Multiply",
            Self::ColorBurn => "ColorBurn",
            Self::LinearBurn => "LinearBurn",
            Self::Lighten => "Lighten",
            Self::Screen => "Screen",
            Self::ColorDodge => "ColorDodge",
            Self::LinearDodge => "LinearDodge",
            Self::Overlay => "Overlay",
            Self::SoftLight => "SoftLight",
            Self::HardLight => "HardLight",
            Self::VividLight => "VividLight",
            Self::Difference => "Difference",
            Self::Exclusion => "Exclusion",
            Self::Hue => "Hue",
            Self::Saturation => "Saturation",
            Self::Color => "Color",
            Self::Luminosity => "Luminosity",
        }
    }
}

impl fmt::Display for BlendMode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// `BlendMode` parse error.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct BlendModeParseError(pub String);

impl FromStr for BlendMode {
    type Err = BlendModeParseError;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        let normalized = s.trim().to_ascii_lowercase();
        // Accept both the snake_case manifest form and the EffectCraft
        // PascalCase form, collapsing `_` so `color_burn` and `ColorBurn`
        // both resolve to the same variant.
        let compact = normalized.replace('_', "");
        Ok(match compact.as_str() {
            "normal" => Self::Normal,
            "dissolve" => Self::Dissolve,
            "darken" => Self::Darken,
            "multiply" => Self::Multiply,
            "colorburn" => Self::ColorBurn,
            "linearburn" => Self::LinearBurn,
            "lighten" => Self::Lighten,
            "screen" => Self::Screen,
            "colordodge" => Self::ColorDodge,
            "lineardodge" => Self::LinearDodge,
            "overlay" => Self::Overlay,
            "softlight" => Self::SoftLight,
            "hardlight" => Self::HardLight,
            "vividlight" => Self::VividLight,
            "difference" => Self::Difference,
            "exclusion" => Self::Exclusion,
            "hue" => Self::Hue,
            "saturation" => Self::Saturation,
            "color" => Self::Color,
            "luminosity" => Self::Luminosity,
            other => return Err(BlendModeParseError(other.to_owned())),
        })
    }
}

/// Layer reveal animation type.
///
/// Single source of truth for the lowercase manifest spelling
/// (`"none"`, `"brush"`, `"drag"`) and strict round-trip parsing: serde,
/// `as_str`, `Display`, and `FromStr` all agree on the canonical form.
/// Non-canonical spellings (e.g. `"Brush"`) are rejected at parse time.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum AnimationTypeVO {
    /// Static layer with no reveal motion.
    #[default]
    None,
    /// Directional brush reveal.
    Brush,
    /// Drag-in reveal.
    Drag,
}

impl AnimationTypeVO {
    /// Return the canonical lowercase string name for this animation type.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "none",
            Self::Brush => "brush",
            Self::Drag => "drag",
        }
    }
}

impl fmt::Display for AnimationTypeVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// `AnimationTypeVO` parse error.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AnimationTypeParseError(pub String);

impl fmt::Display for AnimationTypeParseError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "unsupported animation type: '{}' (expected one of ['none', 'brush', 'drag'])",
            self.0
        )
    }
}

impl std::error::Error for AnimationTypeParseError {}

impl FromStr for AnimationTypeVO {
    type Err = AnimationTypeParseError;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        // Strict: only the canonical lowercase manifest spellings are accepted.
        match s {
            "none" => Ok(Self::None),
            "brush" => Ok(Self::Brush),
            "drag" => Ok(Self::Drag),
            other => Err(AnimationTypeParseError(other.to_owned())),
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
    /// Construct an [`Opacity`] value, clamping `value` into `[0.0, 1.0]`.
    ///
    /// Callers no longer need to clamp defensively; out-of-range input is
    /// silently saturated to the nearest boundary.
    #[must_use]
    pub fn new(value: f64) -> Self {
        Self {
            value: value.clamp(0.0, 1.0),
        }
    }

    /// Return full (`1.0`) opacity.
    #[must_use]
    pub const fn full() -> Self {
        Self { value: 1.0 }
    }

    /// Return the underlying scalar in `[0.0, 1.0]`.
    #[must_use]
    pub const fn value(&self) -> f64 {
        self.value
    }
}

impl Default for Opacity {
    fn default() -> Self {
        Self::full()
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

/// Axis along which a brush stroke sweeps in PSD coordinates.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SweepAxis {
    #[default]
    Horizontal,
    Vertical,
}

/// Animator-owned brush geometry passed to the compositor in PSD pixels.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct BrushStrokeVO {
    pub axis: SweepAxis,
    pub diameter_psd: f64,
}
