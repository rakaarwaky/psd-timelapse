//! Manifest writer capability: reads scripting manifests and writes animator
//! manifests to disk as JSON.
//!
//! The scripting-manifest parser is hand-rolled (per-field `require_*`
//! helpers) instead of `serde_json::from_value::<LayerManifest>` so that
//! error messages stay byte-for-byte compatible with the Python
//! `ManifestWriter._require_typed` copy ("must be str, got int", "field
//! 'visible_range[0]' must be int", …) that both runtimes' stderr output is
//! grepped on during the dual-runtime migration.

use std::fs;
use std::path::{Path, PathBuf};

use psd_scripting::{LayerManifest, ScriptingManifest};
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_shared::utility_common_filesystem::manifest_timestamp;

use crate::contract_animator_protocol::IManifestWriterProtocol;
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for preserving manifest metadata and serializing animator data.
#[derive(Debug, Clone, Copy, Default)]
pub struct ManifestWriter;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IManifestWriterProtocol for ManifestWriter {
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        let path_value = file_path.value.clone();
        let raw = fs::read_to_string(&path_value).map_err(|error| {
            if error.kind() == std::io::ErrorKind::NotFound {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "read: Scripting manifest not found at {path_value}"
                )))
            } else {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "read: failed to read scripting manifest '{path_value}': {error}"
                )))
            }
        })?;
        let value: serde_json::Value = serde_json::from_str(&raw).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "read: Scripting manifest is not valid JSON: {path_value} ({error})"
            )))
        })?;
        let obj = value.as_object().cloned().ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "read: Scripting manifest schema mismatch in {path_value}: root is not an object"
            )))
        })?;
        let total_frames = require_u64(&obj, "total_frames").map_err(|e| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "read: Scripting manifest schema mismatch in {path_value}: {e}"
            )))
        })?;
        let fps = require_f64(&obj, "fps", "Manifest field").map_err(|e| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "read: Scripting manifest schema mismatch in {path_value}: {e}"
            )))
        })?;
        let duration_seconds =
            require_f64(&obj, "duration_seconds", "Manifest field").map_err(|e| {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "read: Scripting manifest schema mismatch in {path_value}: {e}"
                )))
            })?;
        let psd_path = match obj.get("psd_path") {
            Some(serde_json::Value::Null) | None => None,
            Some(serde_json::Value::String(s)) => Some(s.clone()),
            Some(_) => {
                return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                    format!(
                        "read: Scripting manifest schema mismatch in {path_value}: missing or malformed field psd_path"
                    ),
                )));
            }
        };
        let layers_value = obj.get("layers").and_then(|v| v.as_array()).ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "read: Scripting manifest schema mismatch in {path_value}: missing or malformed field layers"
            )))
        })?;
        let mut layers = Vec::with_capacity(layers_value.len());
        for layer in layers_value {
            layers.push(Self::deserialize_layer(layer).map_err(|message| {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "read: Scripting manifest schema mismatch in {path_value}: {message}"
                )))
            })?);
        }
        Ok(ScriptingManifest {
            psd_path,
            total_frames,
            fps,
            duration_seconds,
            layers,
        })
    }

    fn create_animator_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_output_file(output_path, psd_value.as_deref(), run_timestamp);
        if let Some(parent) = file_path.parent().filter(|p| !p.as_os_str().is_empty()) {
            fs::create_dir_all(parent).map_err(|error| {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "failed to create animator manifest directory '{}': {error}",
                    parent.display()
                )))
            })?;
        }
        let json = manifest.to_json().map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to serialize animator manifest: {error}"
            )))
        })?;
        fs::write(&file_path, json).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to write animator manifest '{}': {error}",
                file_path.display()
            )))
        })?;
        Ok(FilePath::from(file_path))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ManifestWriter {
    /// Create a new `ManifestWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn resolve_output_file(
        output_path: Option<&FilePath>,
        psd_value: Option<&str>,
        run_timestamp: Option<&str>,
    ) -> PathBuf {
        let psd_stem = psd_value
            .filter(|v| !v.is_empty())
            .and_then(|psd| Path::new(psd).file_stem().and_then(|s| s.to_str()))
            .map(str::to_owned);

        let Some(out) = output_path.filter(|p| !p.value.is_empty()) else {
            // XDG layout is resolved here from `XDG_DATA_HOME` / `HOME`.
            if let Some(stem) = psd_stem {
                return XDGPaths::psd_output_dir(&stem, run_timestamp)
                    .join("manifest")
                    .join("animator-manifest.json");
            }
            let timestamp_owned = run_timestamp
                .map(str::to_owned)
                .unwrap_or_else(manifest_timestamp);
            return XDGPaths::manifest_dir()
                .join(format!("animator-manifest-{timestamp_owned}.json"));
        };

        let path = Path::new(&out.value);
        let is_dir = path.is_dir()
            || out.value.ends_with('/')
            || out.value.ends_with(std::path::MAIN_SEPARATOR);
        if is_dir {
            let filename = match psd_stem {
                Some(stem) => format!("animator-manifest-{stem}.json"),
                None => {
                    let ts = run_timestamp
                        .map(str::to_owned)
                        .unwrap_or_else(manifest_timestamp);
                    format!("animator-manifest-{ts}.json")
                }
            };
            return path.join(filename);
        }
        path.to_path_buf()
    }

    fn deserialize_layer(payload: &serde_json::Value) -> Result<LayerManifest, String> {
        let obj = payload
            .as_object()
            .ok_or_else(|| "layer is not an object".to_string())?;
        let bounds_obj = obj
            .get("bounds")
            .and_then(|v| v.as_object().cloned())
            .ok_or_else(|| "bounds".to_string())?;
        let x = require_f64(&bounds_obj, "x", "Manifest layer field")?;
        let y = require_f64(&bounds_obj, "y", "Manifest layer field")?;
        let width = require_f64(&bounds_obj, "width", "Manifest layer field")?;
        let height = require_f64(&bounds_obj, "height", "Manifest layer field")?;

        let visible_range_array = obj
            .get("visible_range")
            .and_then(|v| v.as_array().cloned())
            .ok_or_else(|| "visible_range".to_string())?;
        if visible_range_array.len() != 2 {
            return Err("Manifest layer visible_range must contain two frames".to_string());
        }
        let start_frame = require_u64_in_array(&visible_range_array, 0, "Manifest layer field")?;
        let end_frame = require_u64_in_array(&visible_range_array, 1, "Manifest layer field")?;

        let blend_mode =
            optional_str_field(obj, "blend_mode", Some("normal"), "Manifest layer field")?
                .unwrap_or_else(|| "normal".to_owned());
        let mask_texture_path =
            optional_str_field(obj, "mask_texture_path", None, "Manifest layer field")?;

        let id = require_str(obj, "id", "Manifest layer field")?;
        let name = require_str(obj, "name", "Manifest layer field")?;
        let sequence_folder = require_str(obj, "sequence_folder", "Manifest layer field")?;
        let animation_type = require_str(obj, "animation_type", "Manifest layer field")?;
        let motion = require_str(obj, "motion", "Manifest layer field")?;
        let source_direction = require_str(obj, "source_direction", "Manifest layer field")?;

        let visible = obj
            .get("visible")
            .map(|v| v.as_bool().unwrap_or(true))
            .unwrap_or(true);

        let duration = require_f64(obj, "duration", "Manifest layer field")?;
        let clip_duration = require_f64(obj, "clip_duration", "Manifest layer field")?;

        Ok(LayerManifest {
            id,
            name,
            bounds: Rect2D {
                x,
                y,
                width,
                height,
            },
            visible,
            sequence_folder,
            animation_type,
            motion,
            source_direction,
            visible_range: (start_frame, end_frame),
            duration,
            clip_duration,
            blend_mode: if blend_mode.is_empty() {
                "normal".to_owned()
            } else {
                blend_mode
            },
            mask_texture_path,
        })
    }
}

fn require_u64(obj: &serde_json::Map<String, serde_json::Value>, key: &str) -> Result<u64, String> {
    match obj.get(key) {
        Some(serde_json::Value::Number(n)) => n
            .as_u64()
            .ok_or_else(|| format!("Manifest field '{key}' must be u64, got number out of range")),
        _ => Err(format!("Manifest field '{key}' must be u64")),
    }
}

fn require_f64(
    obj: &serde_json::Map<String, serde_json::Value>,
    key: &str,
    scope: &'static str,
) -> Result<f64, String> {
    match obj.get(key) {
        Some(serde_json::Value::Number(n)) => n
            .as_f64()
            .ok_or_else(|| format!("{scope} '{key}' must be a number")),
        _ => Err(format!("{scope} '{key}' must be a number")),
    }
}

fn require_str(
    obj: &serde_json::Map<String, serde_json::Value>,
    key: &str,
    scope: &'static str,
) -> Result<String, String> {
    match obj.get(key) {
        Some(serde_json::Value::String(s)) => Ok(s.clone()),
        Some(other) => Err(format!(
            "{scope} '{key}' must be str, got {}",
            type_name(other)
        )),
        None => Err(format!("{scope} '{key}' must be str")),
    }
}

fn optional_str_field(
    obj: &serde_json::Map<String, serde_json::Value>,
    key: &str,
    default: Option<&str>,
    scope: &'static str,
) -> Result<Option<String>, String> {
    match obj.get(key) {
        None => Ok(default.map(str::to_owned)),
        Some(serde_json::Value::String(s)) => Ok(Some(s.clone())),
        Some(serde_json::Value::Null) => Ok(default.map(str::to_owned)),
        Some(other) => Err(format!(
            "{scope} '{key}' must be str or None, got {}",
            type_name(other)
        )),
    }
}

fn require_u64_in_array(
    array: &[serde_json::Value],
    index: usize,
    scope: &'static str,
) -> Result<u64, String> {
    match array.get(index) {
        Some(serde_json::Value::Number(n)) => n
            .as_u64()
            .ok_or_else(|| format!("{scope} 'visible_range[{index}]' must be int")),
        Some(other) => Err(format!(
            "{scope} 'visible_range[{index}]' must be int, got {}",
            type_name(other)
        )),
        None => Err(format!("{scope} 'visible_range[{index}]' truncated")),
    }
}

fn type_name(value: &serde_json::Value) -> &'static str {
    match value {
        serde_json::Value::Null => "NoneType",
        serde_json::Value::Bool(_) => "bool",
        serde_json::Value::Number(n) => {
            if n.is_i64() || n.is_u64() {
                "int"
            } else {
                "float"
            }
        }
        serde_json::Value::String(_) => "str",
        serde_json::Value::Array(_) => "list",
        serde_json::Value::Object(_) => "dict",
    }
}
