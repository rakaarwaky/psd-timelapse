//! Shared helpers for the Animator manifest sidecar capability.
//!
//! Holds the JSON serialization and output-path resolution logic used by
//! `ManifestWriter` (read + write verbs). Stateless, domain-specific functions.

use std::fs;
use std::path::PathBuf;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::taxonomy_animator_camera_vo::{CameraPhase, CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;

/// Serialize a single `CameraTransformKeyframe` into its JSON object.
fn keyframe_json(k: &CameraTransformKeyframe) -> serde_json::Value {
    serde_json::json!({
        "frame": k.frame_index,
        "camera_position": {
            "x": k.camera_position.x,
            "y": k.camera_position.y,
            "z": k.camera_position.z,
        },
        "camera_pointofinterest": {
            "x": k.camera_pointofinterest.x,
            "y": k.camera_pointofinterest.y,
            "z": k.camera_pointofinterest.z,
        },
        "camera_orientation": {
            "x": k.camera_orientation.x,
            "y": k.camera_orientation.y,
            "z": k.camera_orientation.z,
        },
        "camera_zoom": k.camera_zoom,
    })
}

/// Serialize a `CameraPhase` into `{start_frame, end_frame, keyframes}`.
fn phase_json(phase: &CameraPhase) -> serde_json::Value {
    let keyframes: Vec<serde_json::Value> = phase.keyframes.iter().map(keyframe_json).collect();
    serde_json::json!({
        "start_frame": phase.start_frame,
        "end_frame": phase.end_frame,
        "keyframes": keyframes,
    })
}

/// Serialize a `CameraTimeline` into a human/AI-readable JSON object:
///
/// ```json
/// {
///   "camera_intro":    { "start_frame", "end_frame", "keyframes": [...] },
///   "camera_orbit_start": { ... },
///   "camera_orbit_end":   { ... },
///   "camera_transition":  { ... },
///   "camera_outro":       { ... },
///   "animated": [[layer_index, start_frame, end_frame], ...],
///   "final_end_frame": 320,
///   "final_layer_range": [261, 320]
/// }
/// ```
///
/// The five phase slots carry their sparse keyframes so a reader can see
/// exactly which keyframe belongs to which phase. `animated`,
/// `final_end_frame`, and `final_layer_range` are internal fields marked
/// `#[serde(skip)]` on the struct, so they are emitted here manually.
fn camera_timeline_json(timeline: &CameraTimeline) -> serde_json::Value {
    let animated: Vec<serde_json::Value> = timeline
        .animated
        .iter()
        .map(|&(idx, start, end)| serde_json::json!([idx, start, end]))
        .collect();
    let final_layer_range = timeline
        .final_layer_range
        .map(|(start, end)| serde_json::json!([start, end]));
    serde_json::json!({
        "camera_intro":    phase_json(&timeline.camera_intro),
        "camera_orbit_start": phase_json(&timeline.camera_orbit_start),
        "camera_orbit_end":   phase_json(&timeline.camera_orbit_end),
        "camera_transition":  phase_json(&timeline.camera_transition),
        "camera_outro":       phase_json(&timeline.camera_outro),
        "animated":           animated,
        "final_end_frame":    timeline.final_end_frame,
        "final_layer_range":  final_layer_range,
    })
}

/// Serialize the camera keyframes into a pretty-printed JSON document.
///
/// Also emits a `three_d_layers` list — the authoritative set of layer
/// names that MUST have `threeD` + `motionBlur` enabled so the 3D camera
/// frames/spotlights the design. This centralizes the "which layers are 3D"
/// decision in the animator crate (see `three_d_layer_names`).
pub fn camera_manifest_json(
    transforms: &[CameraTransformKeyframe],
    three_d_layers: &[String],
    timeline: Option<&CameraTimeline>,
) -> Result<String, AnimatorDomainError> {
    let entries: Vec<serde_json::Value> = transforms.iter().map(keyframe_json).collect();
    let three_d_array: Vec<serde_json::Value> = three_d_layers
        .iter()
        .map(|s| serde_json::Value::String(s.clone()))
        .collect();
    let mut map = serde_json::Map::new();
    map.insert(
        "camera_keyframes".to_owned(),
        serde_json::Value::Array(entries),
    );
    if let Some(tl) = timeline {
        map.insert("camera_timeline".to_owned(), camera_timeline_json(tl));
    }
    map.insert(
        "three_d_layers".to_owned(),
        serde_json::Value::Array(three_d_array),
    );
    serde_json::to_string_pretty(&serde_json::Value::Object(map)).map_err(|error| {
        AnimatorDomainError::from(AnimatorManifestError::new(format!(
            "failed to serialize camera manifest: {error}"
        )))
    })
}

/// Serialize a sub-manifest (brush or drag) into a pretty-printed JSON document.
pub fn sub_manifest_json(
    root_key: &str,
    entries: &[serde_json::Value],
) -> Result<String, AnimatorDomainError> {
    let value = serde_json::Value::Object(serde_json::Map::from_iter([(
        root_key.to_owned(),
        serde_json::Value::Array(entries.to_vec()),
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
) -> Result<Vec<serde_json::Value>, AnimatorDomainError> {
    let mut has_brush = false;
    let entries: Vec<serde_json::Value> = manifest
        .layers
        .values()
        .filter_map(|layer| {
            if layer.motion_keyframes.is_empty() {
                return None;
            }
            has_brush = true;
            Some(serde_json::json!({
                "layer_id": layer.layer_id,
                "name": layer.name,
                "animation_type": layer.animation_type,
                "motion_keyframes": layer.motion_keyframes.iter().map(|k| serde_json::json!({
                    "frame": k.frame,
                    "x": k.x,
                    "y": k.y,
                    "opacity": k.opacity,
                })).collect::<Vec<_>>(),
            }))
        })
        .collect();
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
) -> Result<Vec<serde_json::Value>, AnimatorDomainError> {
    let mut has_drag = false;
    let entries: Vec<serde_json::Value> = manifest
        .layers
        .values()
        .filter_map(|layer| {
            if layer.drag_keyframes.is_empty() {
                return None;
            }
            has_drag = true;
            Some(serde_json::json!({
                "layer_id": layer.layer_id,
                "name": layer.name,
                "animation_type": layer.animation_type,
                "source_direction": layer.source_direction,
                "drag_keyframes": layer.drag_keyframes.iter().map(|k| serde_json::json!({
                    "frame": k.frame,
                    "x": k.x,
                    "y": k.y,
                })).collect::<Vec<_>>(),
            }))
        })
        .collect();
    if !has_drag {
        return Err(AnimatorDomainError::from(AnimatorManifestError::new(
            "animator manifest carries no drag keyframes",
        )));
    }
    Ok(entries)
}
