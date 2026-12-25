//! Manifest writer capability: reads scripting manifests and writes animator manifests to disk as JSON.
//!
//! Additionally writes a standalone `camera-manifest.json` carrying per-frame
//! camera transform keyframes (position, rotation/pan-tilt, zoom scale).
//!
//! This capability implements `IManifestWriterProtocol` (read + sidecar
//! writes) and reuses all stateless JSON serialization and path-resolution
//! logic from `utility_manifest_writer_shared`.

use std::fs;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_protocol::IManifestWriterProtocol;
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;
use crate::utility_manifest_writer_shared::{
    collect_brush_entries, collect_drag_entries, resolve_camera_output_file,
    resolve_sub_manifest_output_file, sub_manifest_json, write_sub_manifest,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for preserving manifest metadata and serializing animator data.
/// Implements `IManifestWriterProtocol` (read + sidecar writes).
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
                    "Scripting manifest not found at {path_value}"
                )))
            } else {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "failed to read scripting manifest '{path_value}': {error}"
                )))
            }
        })?;
        let value: serde_json::Value = serde_json::from_str(&raw).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: {error}"
            )))
        })?;
        if !value.is_object() {
            return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                format!(
                    "Scripting manifest schema mismatch in {path_value}: root is not an object"
                ),
            )));
        }
        if let Some(field) = probe_root_field(&value) {
            return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                format!(
                    "Scripting manifest schema mismatch in {path_value}: missing or malformed field '{field}'"
                ),
            )));
        }
        let layers = value.get("layers").and_then(serde_json::Value::as_array);
        if let Some(field) = layers.and_then(|layers| layers.iter().find_map(probe_layer_entry)) {
            return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                format!(
                    "Scripting manifest schema mismatch in {path_value}: missing or malformed field '{field}'"
                ),
            )));
        }
        let manifest: ScriptingManifest = serde_json::from_value(value).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: {error}"
            )))
        })?;
        Ok(manifest)
    }

    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let transforms = manifest
            .camera_transform_keyframes
            .as_ref()
            .ok_or_else(|| {
                AnimatorDomainError::from(AnimatorManifestError::new(
                    "animator manifest carries no camera transform keyframes",
                ))
            })?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path =
            resolve_camera_output_file(output_path, psd_value.as_deref(), run_timestamp);
        let json = crate::utility_manifest_writer_shared::camera_manifest_json(transforms)?;
        write_sub_manifest(&file_path, &json, "camera")
    }

    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let entries = collect_brush_entries(manifest)?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "brush-manifest",
        );
        let json = sub_manifest_json("brush_layers", &entries)?;
        write_sub_manifest(&file_path, &json, "brush")
    }

    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let entries = collect_drag_entries(manifest)?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "drag-manifest",
        );
        let json = sub_manifest_json("drag_layers", &entries)?;
        write_sub_manifest(&file_path, &json, "drag")
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ManifestWriter {
    /// Create a new `ManifestWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}

/// Validate a root-level `ScriptingManifest` field against the scripting
/// manifest schema; returns the offending field name when the check fails.
fn probe_root_field(value: &serde_json::Value) -> Option<&'static str> {
    let is_missing_or_malformed = |field: &str, expects: fn(&serde_json::Value) -> bool| {
        value.get(field).is_none_or(|v| v.is_null() || !expects(v))
    };
    if is_missing_or_malformed("total_frames", serde_json::Value::is_u64) {
        return Some("total_frames");
    }
    // `as_f64` also accepts integer JSON numbers, matching the baseline
    // `require_f64` behavior for fields like `fps: 30`.
    let is_number = |v: &serde_json::Value| v.as_f64().is_some();
    for field in ["fps", "duration_seconds"] {
        if is_missing_or_malformed(field, is_number) {
            return Some(field);
        }
    }
    if value
        .get("psd_path")
        .is_some_and(|v| !v.is_null() && !v.is_string())
    {
        return Some("psd_path");
    }
    let layers = value.get("layers");
    if layers.is_none_or(serde_json::Value::is_null)
        || !layers.is_some_and(serde_json::Value::is_array)
    {
        return Some("layers");
    }
    None
}

/// Validate one `LayerManifest` entry; returns the offending field name.
fn probe_layer_entry(layer: &serde_json::Value) -> Option<&'static str> {
    let get = |key: &str| layer.get(key);
    if !get("id").is_some_and(serde_json::Value::is_string) {
        return Some("id");
    }
    if !get("name").is_some_and(serde_json::Value::is_string) {
        return Some("name");
    }
    if !get("bounds").is_some_and(serde_json::Value::is_object) {
        return Some("bounds");
    }
    if let Some(bounds) = get("bounds") {
        for key in ["x", "y", "width", "height"] {
            if !bounds.get(key).is_some_and(serde_json::Value::is_number) {
                return Some(key);
            }
        }
    }
    let visible_range_ok = get("visible_range")
        .and_then(serde_json::Value::as_array)
        .is_some_and(|visible_range| {
            visible_range.len() == 2
                && visible_range
                    .iter()
                    .all(|value| value.is_i64() || value.is_u64())
        });
    if !visible_range_ok {
        return Some("visible_range");
    }
    for key in [
        "sequence_folder",
        "animation_type",
        "motion",
        "source_direction",
    ] {
        if !get(key).is_some_and(serde_json::Value::is_string) {
            return Some(key);
        }
    }
    for key in ["duration", "clip_duration"] {
        if !get(key).is_some_and(serde_json::Value::is_number) {
            return Some(key);
        }
    }
    // `mask_texture_path` is optional; only an *invalid* present value is
    // malformed. A missing key is fine, so check it first.
    if get("mask_texture_path").is_some_and(|v| !v.is_null() && !v.is_string()) {
        return Some("mask_texture_path");
    }
    // A missing `blend_mode` is fine — `LayerManifest.blend_mode` carries a
    // `#[serde(default)]` ("normal") plus a null-coercing deserializer, so
    // only a non-null, non-string value is malformed.
    if get("blend_mode").is_some_and(|v| !v.is_null() && !v.is_string()) {
        return Some("blend_mode");
    }
    None
}
