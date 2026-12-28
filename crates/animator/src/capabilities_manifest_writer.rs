//! Manifest writer capability: reads scripting manifests and writes animator manifests to disk as JSON.
//!
//! Additionally writes a standalone `camera-manifest.json` carrying per-frame
//! camera transform keyframes (position, rotation/pan-tilt, zoom scale).
//!
//! This capability implements `IManifestWriterProtocol` (read + sidecar
//! writes). All stateless JSON serialization and path-resolution helpers live
//! in Block 3 (module helpers): each is domain-specific to the manifest
//! sidecar format and has a single consumer (this capability).

use std::fs;
use std::path::{Path, PathBuf};

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_shared::utility_common_filesystem::{
    is_directory_output, resolve_manifest_output, write_json_artifact,
};

use crate::contract_animator_protocol::IManifestWriterProtocol;
use crate::taxonomy_animator_camera_vo::{CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::{
    AnimatorManifestVO, CameraManifestKeyframeVO, CameraManifestPositionVO, CameraManifestVO,
    SimpleLayerVO,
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
                "Scripting manifest is not valid JSON: {path_value} ({error})"
            )))
        })?;
        if !value.is_object() {
            return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                format!(
                    "Scripting manifest schema mismatch in {path_value}: root is not an object"
                ),
            )));
        }
        serde_path_to_error::deserialize(value).map_err(|error| {
            let path = error.path().to_string();
            let field = path.rsplit('.').next().unwrap_or(&path);
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: missing or malformed field '{field}' at {path}: {}",
                error.inner().to_string().replace('`', "'")
            )))
        })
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
        // Use the authoritative 3D-layer whitelist produced by the camera
        // projection capability (see `three_d_layer_names`), carried on the
        // manifest by the runner — no scattered recomputation here.
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "camera-manifest",
        );
        let json = Self::camera_manifest_json(
            transforms,
            &manifest.camera_three_d_layers,
            manifest.camera_timeline.as_ref(),
        )?;
        Self::write_sub_manifest(&file_path, &json, "camera")
    }

    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        // The brush path capability owns the end-to-end brush-manifest build
        // (`build_brush_manifest`); the writer just serialises the pre-built
        // entries it carried on the manifest. No build means no brush layers:
        // nothing to write (`Ok(None)`), distinct from a real IO failure.
        let Some(build) = manifest.brush_manifest_build.as_ref() else {
            return Ok(None);
        };
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "brush-manifest",
        );
        let json = Self::sub_manifest_json("brush_layers", &build.entries)?;
        Self::write_sub_manifest(&file_path, &json, "brush").map(Some)
    }

    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, AnimatorDomainError> {
        // The drag path capability owns the end-to-end drag-manifest build
        // (`build_drag_manifest`); the writer just serialises the pre-built
        // entries it carried on the manifest. No build means no drag layers:
        // nothing to write (`Ok(None)`), distinct from a real IO failure.
        let Some(build) = manifest.drag_manifest_build.as_ref() else {
            return Ok(None);
        };
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "drag-manifest",
        );
        let json = Self::sub_manifest_json("drag_layers", &build.entries)?;
        Self::write_sub_manifest(&file_path, &json, "drag").map(Some)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ManifestWriter {
    /// Create a new `ManifestWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Serialize the camera keyframes into a pretty-printed JSON document.
    ///
    /// Each keyframe in `camera_keyframes` carries a `camera_timeline` label
    /// (one of `camera_intro`, `camera_motion_track_start`, `camera_motion_track_end`,
    /// `camera_transition`, `camera_outro`) so a reader can immediately see
    /// which `CameraTimeline` phase owns the keyframe. Also emits a
    /// `three_d_layers` list — the authoritative set of layer names that MUST
    /// have `threeD` + `motionBlur` enabled so the 3D camera frames/spotlights
    /// the design.
    ///
    /// Key ordering within each keyframe object relies on the `serde_json`
    /// `preserve_order` feature; without it the map falls back to alphabetical
    /// ordering.
    fn camera_manifest_json(
        transforms: &[CameraTransformKeyframe],
        three_d_layers: &[String],
        timeline: Option<&CameraTimeline>,
    ) -> Result<String, AnimatorDomainError> {
        let manifest = CameraManifestVO {
            camera_keyframes: Some(
                transforms
                    .iter()
                    .map(|k| CameraManifestKeyframeVO {
                        frame: k.frame_index as u64,
                        camera_timeline: timeline
                            .map(|tl| Self::classify_phase_name(tl, k.frame_index).to_owned()),
                        position: Some(CameraManifestPositionVO {
                            x: f64::from(k.camera_position.x),
                            y: f64::from(k.camera_position.y),
                            z: f64::from(-k.camera_position.z),
                        }),
                    })
                    .collect(),
            ),
            three_d_layers: Some(three_d_layers.to_vec()),
        };
        serde_json::to_string_pretty(&manifest).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to serialize camera manifest: {error}"
            )))
        })
    }

    /// Classify a frame index into its owning camera phase slot. Returns the
    /// human-readable `CameraTimeline` phase name written into each
    /// `camera_keyframes` entry under the `camera_timeline` key.
    fn classify_phase_name(timeline: &CameraTimeline, frame_index: usize) -> &'static str {
        timeline.classify_frame_to_phase(frame_index).as_str()
    }

    /// Serialize a sub-manifest (brush or drag) into a pretty-printed JSON document.
    fn sub_manifest_json(
        root_key: &str,
        entries: &[SimpleLayerVO],
    ) -> Result<String, AnimatorDomainError> {
        // The simplified manifest maps layer name -> layer entry.
        let mut map = serde_json::Map::new();
        for entry in entries {
            map.insert(
                entry.name.clone(),
                serde_json::to_value(entry).map_err(|error| {
                    AnimatorDomainError::from(AnimatorManifestError::new(format!(
                        "failed to serialize layer entry {name}: {error}",
                        name = entry.name
                    )))
                })?,
            );
        }
        let value = serde_json::Value::Object(serde_json::Map::from_iter([(
            root_key.to_owned(),
            serde_json::Value::Object(map),
        )]));
        serde_json::to_string_pretty(&value).map_err(|error| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "failed to serialize {root_key} manifest: {error}"
            )))
        })
    }

    /// Resolve a sub-manifest output file path, honoring the `animator-manifest`
    /// rename convention when `output_path` is a file (not a directory).
    #[must_use]
    fn resolve_sub_manifest_output_file(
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

        let out_value = output_path
            .filter(|p| !p.value.is_empty())
            .map(|p| p.value.as_str());
        let mut resolved =
            resolve_manifest_output(stem, out_value, psd_stem.as_deref(), run_timestamp);
        if let Some(out) = out_value
            && !is_directory_output(out)
            && let Some(file_stem) = resolved.file_stem().and_then(|s| s.to_str())
        {
            if file_stem.starts_with("animator-manifest") {
                let renamed = format!("{}.json", file_stem.replacen("animator-manifest", stem, 1));
                resolved.set_file_name(renamed);
            } else {
                resolved.set_file_name(format!("{stem}-{file_stem}.json"));
            }
        }
        resolved
    }

    /// Write a sub-manifest file, creating parent directories as needed.
    fn write_sub_manifest(
        file_path: &Path,
        json: &str,
        stem: &str,
    ) -> Result<FilePath, AnimatorDomainError> {
        write_json_artifact(file_path, json).map_err(|(stage, error)| {
            let message = if stage == "create_dir" {
                let parent = file_path.parent().unwrap_or_else(|| Path::new(""));
                format!(
                    "failed to create {stem} manifest directory '{}': {error}",
                    parent.display()
                )
            } else {
                format!(
                    "failed to write {stem} manifest '{}': {error}",
                    file_path.display()
                )
            };
            AnimatorDomainError::from(AnimatorManifestError::new(message))
        })?;
        Ok(FilePath::from(file_path.to_path_buf()))
    }
}
