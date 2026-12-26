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
///
/// Field order is intentional (human/AI readability): `frame` first, then
/// `camera_timeline` (added later by `camera_manifest_json`), then
/// `camera_zoom`, `camera_pointofinterest`, `camera_position`,
/// `camera_orientation`.
fn keyframe_json(k: &CameraTransformKeyframe) -> serde_json::Value {
    serde_json::json!({
        "frame": k.frame_index,
        "camera_zoom": k.camera_zoom,
        "camera_pointofinterest": {
            "x": k.camera_pointofinterest.x,
            "y": k.camera_pointofinterest.y,
            "z": k.camera_pointofinterest.z,
        },
        "camera_position": {
            "x": k.camera_position.x,
            "y": k.camera_position.y,
            "z": k.camera_position.z,
        },
        "camera_orientation": {
            "x": k.camera_orientation.x,
            "y": k.camera_orientation.y,
            "z": k.camera_orientation.z,
        },
    })
}

/// Serialize a `CameraPhase` into `{start_frame, end_frame, keyframes}`.
///
/// Used by `camera_timeline_json` and by any consumer that wants the
/// per-phase span + sparse keyframe list.
fn phase_json(phase: &CameraPhase) -> serde_json::Value {
    let keyframes: Vec<serde_json::Value> = phase.keyframes.iter().map(keyframe_json).collect();
    serde_json::json!({
        "start_frame": phase.start_frame,
        "end_frame": phase.end_frame,
        "keyframes": keyframes,
    })
}

/// Serialize a `CameraTimeline` into a human/AI-readable JSON object.
///
/// Carries all five phase slots with their sparse keyframes plus the
/// internal `animated` ranges, `final_end_frame`, and `final_layer_range`.
/// The three internal fields are marked `#[serde(skip)]` on the struct,
/// so they are emitted here manually.
#[must_use]
pub fn camera_timeline_json(timeline: &CameraTimeline) -> serde_json::Value {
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

/// Classify a frame index into its owning camera phase slot. Returns the
/// human-readable `CameraTimeline` phase name written into each
/// `camera_keyframes` entry under the `camera_timeline` key.
fn classify_phase_name(timeline: &CameraTimeline, frame_index: usize) -> &'static str {
    match timeline.classify_frame_to_phase(frame_index) {
        0 => "camera_intro",
        1 => "camera_orbit_start",
        2 => "camera_orbit_end",
        3 => "camera_transition",
        _ => "camera_outro",
    }
}

/// Serialize the camera keyframes into a pretty-printed JSON document.
///
/// Each keyframe in `camera_keyframes` carries a `camera_timeline` label (one
/// of `camera_intro`, `camera_orbit_start`, `camera_orbit_end`,
/// `camera_transition`, `camera_outro`) so a reader can immediately see which
/// `CameraTimeline` phase owns the keyframe. Also emits a `three_d_layers`
/// list — the authoritative set of layer names that MUST have `threeD` +
/// `motionBlur` enabled so the 3D camera frames/spotlights the design. This
/// centralizes the "which layers are 3D" decision in the animator crate (see
/// `three_d_layer_names`).
///
/// Key ordering within each keyframe object relies on the `serde_json`
/// `preserve_order` feature; without it the map falls back to alphabetical
/// ordering.
pub fn camera_manifest_json(
    transforms: &[CameraTransformKeyframe],
    three_d_layers: &[String],
    timeline: Option<&CameraTimeline>,
) -> Result<String, AnimatorDomainError> {
    let entries: Vec<serde_json::Value> = transforms
        .iter()
        .map(|k| {
            // Build the object in the exact intended order (requires the
            // serde_json `preserve_order` feature so keys are NOT re-sorted
            // alphabetically): frame, camera_timeline, camera_zoom,
            // camera_pointofinterest, camera_position, camera_orientation.
            let mut map = serde_json::Map::new();
            map.insert("frame".to_owned(), serde_json::Value::from(k.frame_index));
            if let Some(tl) = timeline {
                map.insert(
                    "camera_timeline".to_owned(),
                    serde_json::Value::String(classify_phase_name(tl, k.frame_index).to_owned()),
                );
            }
            map.insert(
                "camera_zoom".to_owned(),
                serde_json::Value::from(k.camera_zoom),
            );
            map.insert(
                "camera_pointofinterest".to_owned(),
                serde_json::json!({
                    "x": k.camera_pointofinterest.x,
                    "y": k.camera_pointofinterest.y,
                    "z": k.camera_pointofinterest.z,
                }),
            );
            map.insert(
                "camera_position".to_owned(),
                serde_json::json!({
                    "x": k.camera_position.x,
                    "y": k.camera_position.y,
                    "z": k.camera_position.z,
                }),
            );
            map.insert(
                "camera_orientation".to_owned(),
                serde_json::json!({
                    "x": k.camera_orientation.x,
                    "y": k.camera_orientation.y,
                    "z": k.camera_orientation.z,
                }),
            );
            serde_json::Value::Object(map)
        })
        .collect();
    let three_d_array: Vec<serde_json::Value> = three_d_layers
        .iter()
        .map(|s| serde_json::Value::String(s.clone()))
        .collect();
    let value = serde_json::Value::Object(serde_json::Map::from_iter([
        (
            "camera_keyframes".to_owned(),
            serde_json::Value::Array(entries),
        ),
        (
            "three_d_layers".to_owned(),
            serde_json::Value::Array(three_d_array),
        ),
    ]));
    serde_json::to_string_pretty(&value).map_err(|error| {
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
