//! Scripting manifest value objects written by scripting and consumed downstream.

use std::fs;
use std::path::Path;

use psd_shared::taxonomy_common_vo::Rect2D;
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_constant::DEFAULT_FPS;
use crate::taxonomy_scripting_error::ScriptingError;

/// Individual layer manifest entry within a [`ScriptingManifest`].
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LayerManifest {
    /// Canonical layer identifier (e.g. `"layer_1"`).
    pub id: String,
    /// Canonical display name.
    pub name: String,
    /// Tight content bounds in document coordinates.
    pub bounds: Rect2D,
    /// PSD visibility eye-toggle state.
    pub visible: bool,
    /// Filesystem-safe relative sequence folder (e.g. `"layer_1/"`).
    pub sequence_folder: String,
    /// Reveal style string (`"none"`, `"brush"`, `"drag"`).
    pub animation_type: String,
    /// Motion axis (`""`, `"horizontal"`, `"vertical"`, `"diagonal"`).
    pub motion: String,
    /// Semantic source direction (`"center"`, `"top"`, `"bottom"`, `"left"`, `"right"`, etc.).
    pub source_direction: String,
    /// Inclusive-start / exclusive-end frame range `[start_frame, end_frame]`.
    pub visible_range: (u64, u64),
    /// Layer visibility or reveal duration in seconds (rounded to 3 decimal places).
    pub duration: f64,
    /// Post-reveal silhouette clip duration in seconds (rounded to 3 decimal places).
    pub clip_duration: f64,
    /// Canonical snake_case blend mode string.
    pub blend_mode: String,
    /// Optional sidecar mask filename for FX layers with real masks.
    pub mask_texture_path: Option<String>,
}

/// Sequential layer timeline manifest produced by the Scripting crate.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ScriptingManifest {
    /// Source PSD path string, if known.
    pub psd_path: Option<String>,
    /// Total frame count for the timeline.
    pub total_frames: u64,
    /// Target frames per second.
    pub fps: f64,
    /// Total timeline duration in seconds (rounded to 3 decimal places by the writer to avoid IEEE-754 noise).
    pub duration_seconds: f64,
    /// Ordered layer manifest entries.
    pub layers: Vec<LayerManifest>,
}

impl Default for ScriptingManifest {
    fn default() -> Self {
        Self {
            psd_path: None,
            total_frames: 0,
            fps: DEFAULT_FPS,
            duration_seconds: 0.0,
            layers: Vec::new(),
        }
    }
}

impl ScriptingManifest {
    /// Serialize the manifest as pretty-printed JSON (2-space indent, matching Python `json.dumps(..., indent=2)`).
    pub fn to_json(&self) -> Result<String, serde_json::Error> {
        serde_json::to_string_pretty(self)
    }

    /// Deserialize a `ScriptingManifest` from a JSON string.
    pub fn from_json(raw: &str) -> Result<Self, ScriptingError> {
        serde_json::from_str(raw).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to parse scripting manifest JSON: {error}"
            ))
        })
    }

    /// Read and deserialize a `ScriptingManifest` from a JSON file on disk.
    pub fn from_file(path: impl AsRef<Path>) -> Result<Self, ScriptingError> {
        let path = path.as_ref();
        let raw = fs::read_to_string(path).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to read scripting manifest '{}': {error}",
                path.display()
            ))
        })?;
        serde_json::from_str(&raw).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to parse scripting manifest '{}': {error}",
                path.display()
            ))
        })
    }
}
