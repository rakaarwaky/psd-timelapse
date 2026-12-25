//! Shared helpers for the Animator manifest sidecar capability.
//!
//! Holds the JSON serialization and output-path resolution logic used by
//! `ManifestWriter` (read + write verbs). Stateless, domain-specific functions.

use std::fs;
use std::path::PathBuf;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::taxonomy_animator_camera_vo::CameraTransformKeyframe;
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;
use serde_json::{Map, Value, json, to_value};

/// Serialize the camera keyframes into a pretty-printed JSON document.
pub fn camera_manifest_json(
    transforms: &[CameraTransformKeyframe],
) -> Result<String, AnimatorDomainError> {
    let entries: Vec<Value> = transforms
        .iter()
        .map(|k| {
            json!({
                "frame": k.frame_index,
                "position": { "x": k.position.x, "y": k.position.y, "z": k.position.z },
                "target": { "x": k.target.x, "y": k.target.y, "z": k.target.z },
                "up": { "x": k.up.x, "y": k.up.y, "z": k.up.z },
                "rotation": { "x": k.tilt_x_degrees, "y": k.tilt_y_degrees },
                "pan": { "x": k.pan_x, "y": k.pan_y },
                "scale": k.zoom,
            })
        })
        .collect();
    let value = Value::Object(Map::from_iter([(
        "camera_keyframes".to_owned(),
        Value::Array(entries),
    )]));
    serde_json::to_string_pretty(&value).map_err(|error| {
        AnimatorDomainError::from(AnimatorManifestError::new(format!(
            "failed to serialize camera manifest: {error}"
        )))
    })
}

/// Serialize a sub-manifest (brush or drag) into a pretty-printed JSON document.
pub fn sub_manifest_json(root_key: &str, entries: &[Value]) -> Result<String, AnimatorDomainError> {
    let value = Value::Object(Map::from_iter([(
        root_key.to_owned(),
        Value::Array(entries.to_vec()),
    )]));
    serde_json::to_string_pretty(&value).map_err(|error| {
        AnimatorDomainError::from(AnimatorManifestError::new(format!(
            "failed to serialize {root_key} manifest: {error}"
        )))
    })
}

/// Resolve the camera manifest output path.
#[must_use]
pub fn resolve_camera_output_file(
    output_path: Option<&FilePath>,
    psd_value: Option<&str>,
    run_timestamp: Option<&str>,
) -> PathBuf {
    resolve_sub_manifest_output_file(output_path, psd_value, run_timestamp, "camera-manifest")
}

/// Resolve a sub-manifest output file path, honoring the `animator-manifest`
/// rename convention when `output_path` is a file (not a directory).
#[must_use]
pub fn resolve_sub_manifest_output_file(
    output_path: Option<&FilePath>,
    psd_value: Option<&str>,
    run_timestamp: Option<&str>,
    stem: &str,
) -> PathBuf {
    let psd_stem = psd_value.filter(|v| !v.is_empty()).and_then(|psd| {
        PsdFilePathVO::new(psd)
            .as_ref()
            .file_stem()
            .and_then(|s| s.to_str())
            .map(str::to_owned)
    });

    let Some(out) = output_path.filter(|p| !p.value.is_empty()) else {
        if let Some(s) = psd_stem {
            return XDGPaths::psd_output_dir(&s, run_timestamp)
                .join("manifest")
                .join(format!("{stem}.json"));
        }
        let timestamp_owned = run_timestamp
            .map(str::to_owned)
            .unwrap_or_else(psd_shared::utility_common_filesystem::manifest_timestamp);
        return XDGPaths::manifest_dir().join(format!("{stem}-{timestamp_owned}.json"));
    };

    let manifest_path = ManifestPathVO::new(out.value.as_str());
    let path = manifest_path.as_ref();
    let is_dir =
        path.is_dir() || out.value.ends_with('/') || out.value.ends_with(std::path::MAIN_SEPARATOR);
    if is_dir {
        let filename = match psd_stem {
            Some(s) => format!("{stem}-{s}.json"),
            None => {
                let ts = run_timestamp
                    .map(str::to_owned)
                    .unwrap_or_else(psd_shared::utility_common_filesystem::manifest_timestamp);
                format!("{stem}-{ts}.json")
            }
        };
        return path.join(filename);
    }
    let mut sub_path = path.to_path_buf();
    if let Some(file_stem) = sub_path.file_stem().and_then(|s| s.to_str()) {
        if file_stem.starts_with("animator-manifest") {
            let renamed = format!("{}.json", file_stem.replacen("animator-manifest", stem, 1));
            sub_path.set_file_name(renamed);
        } else {
            sub_path.set_file_name(format!("{stem}-{file_stem}.json"));
        }
    }
    sub_path
}

/// Write a sub-manifest file, creating parent directories as needed.
pub fn write_sub_manifest(
    file_path: &PathBuf,
    json: &str,
    stem: &str,
) -> Result<FilePath, AnimatorDomainError> {
    if let Some(parent) = file_path.parent().filter(|p| !p.as_os_str().is_empty()) {
        fs::create_dir_all(parent).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to create {stem} manifest directory '{}': {error}",
                parent.display()
            )))
        })?;
    }
    fs::write(file_path, json).map_err(|error| {
        AnimatorDomainError::from(AnimatorManifestError::new(format!(
            "failed to write {stem} manifest '{}': {error}",
            file_path.display()
        )))
    })?;
    Ok(FilePath::from(file_path.clone()))
}

/// Collect brush-reveal layer entries from the manifest's keyframes.
/// Returns `(has_brush, entries)`.
pub fn collect_brush_entries(
    manifest: &AnimatorManifestVO,
) -> Result<Vec<Value>, AnimatorDomainError> {
    let mut has_brush = false;
    let mut entries: Vec<Value> = Vec::new();
    for layer in manifest.layers.values() {
        if layer.motion_keyframes.is_empty() {
            continue;
        }
        has_brush = true;
        let motion_keyframes = to_value(&layer.motion_keyframes).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to serialize brush manifest: {error}"
            )))
        })?;
        entries.push(json!({
            "layer_id": layer.layer_id,
            "name": layer.name,
            "animation_type": layer.animation_type,
            "motion_keyframes": motion_keyframes,
        }));
    }
    if !has_brush {
        return Err(AnimatorDomainError::from(AnimatorManifestError::new(
            "animator manifest carries no brush motion keyframes",
        )));
    }
    Ok(entries)
}

/// Collect drag-path layer entries from the manifest's keyframes.
/// Returns the entries; errors when no layer carries drag keyframes.
pub fn collect_drag_entries(
    manifest: &AnimatorManifestVO,
) -> Result<Vec<Value>, AnimatorDomainError> {
    let mut has_drag = false;
    let mut entries: Vec<Value> = Vec::new();
    for layer in manifest.layers.values() {
        if layer.drag_keyframes.is_empty() {
            continue;
        }
        has_drag = true;
        let drag_keyframes = to_value(&layer.drag_keyframes).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to serialize drag manifest: {error}"
            )))
        })?;
        entries.push(json!({
            "layer_id": layer.layer_id,
            "name": layer.name,
            "animation_type": layer.animation_type,
            "source_direction": layer.source_direction,
            "drag_keyframes": drag_keyframes,
        }));
    }
    if !has_drag {
        return Err(AnimatorDomainError::from(AnimatorManifestError::new(
            "animator manifest carries no drag keyframes",
        )));
    }
    Ok(entries)
}
