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
use std::path::PathBuf;

use psd_scripting::{LayerManifest, ScriptingManifest};
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::contract_animator_protocol::IManifestWriterProtocol;
use crate::taxonomy_animator_camera_vo::{CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorManifestError};
use crate::taxonomy_animator_vo::AnimatorManifestVO;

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
        let obj = value.as_object().cloned().ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: root is not an object"
            )))
        })?;
        let total_frames = Self::require_u64(&obj, "total_frames").map_err(|e| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: missing or malformed field {e}"
            )))
        })?;
        let fps = Self::require_f64(&obj, "fps").map_err(|e| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: missing or malformed field {e}"
            )))
        })?;
        let duration_seconds = Self::require_f64(&obj, "duration_seconds").map_err(|e| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: missing or malformed field {e}"
            )))
        })?;
        let psd_path = match obj.get("psd_path") {
            Some(serde_json::Value::Null) | None => None,
            Some(serde_json::Value::String(s)) => Some(s.clone()),
            Some(_) => {
                return Err(AnimatorDomainError::from(AnimatorManifestError::new(
                    format!(
                        "Scripting manifest schema mismatch in {path_value}: missing or malformed field psd_path"
                    ),
                )));
            }
        };
        let layers_value = obj.get("layers").and_then(|v| v.as_array()).ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(format!(
                "Scripting manifest schema mismatch in {path_value}: missing or malformed field layers"
            )))
        })?;
        let mut layers = Vec::with_capacity(layers_value.len());
        for layer in layers_value {
            layers.push(Self::deserialize_layer(layer).map_err(|message| {
                AnimatorDomainError::from(AnimatorManifestError::new(format!(
                    "Scripting manifest schema mismatch in {path_value}: missing or malformed field {message}"
                )))
            })?);
        }
        let canvas = match obj.get("canvas") {
            None => None,
            Some(serde_json::Value::Null) => None,
            Some(c) => {
                let width = c
                    .get("width")
                    .and_then(|v| v.as_f64())
                    .ok_or_else(|| {
                        AnimatorDomainError::from(AnimatorManifestError::new(format!(
                            "Scripting manifest schema mismatch in {path_value}: missing or malformed field canvas.width"
                        )))
                    })?;
                let height = c
                    .get("height")
                    .and_then(|v| v.as_f64())
                    .ok_or_else(|| {
                        AnimatorDomainError::from(AnimatorManifestError::new(format!(
                            "Scripting manifest schema mismatch in {path_value}: missing or malformed field canvas.height"
                        )))
                    })?;
                Some(psd_scripting::CanvasVO { width, height })
            }
        };
        Ok(ScriptingManifest {
            canvas,
            psd_path,
            total_frames,
            fps,
            duration_seconds,
            layers,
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
        let file_path =
            Self::resolve_camera_output_file(output_path, psd_value.as_deref(), run_timestamp);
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
    ) -> Result<FilePath, AnimatorDomainError> {
        // The brush path capability owns the end-to-end brush-manifest build
        // (`build_brush_manifest`); the writer just serialises the pre-built
        // entries it carried on the manifest. Errors when nothing was built
        // (no brush layers), matching the pre-refactor semantics.
        let build = manifest.brush_manifest_build.as_ref().ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(
                "animator manifest carries no brush motion keyframes",
            ))
        })?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "brush-manifest",
        );
        let json = Self::sub_manifest_json("brush_layers", &build.entries)?;
        Self::write_sub_manifest(&file_path, &json, "brush")
    }

    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        // The drag path capability owns the end-to-end drag-manifest build
        // (`build_drag_manifest`); the writer just serialises the pre-built
        // entries it carried on the manifest. Errors when nothing was built
        // (no drag layers), matching the pre-refactor semantics.
        let build = manifest.drag_manifest_build.as_ref().ok_or_else(|| {
            AnimatorDomainError::from(AnimatorManifestError::new(
                "animator manifest carries no drag keyframes",
            ))
        })?;
        let psd_value: Option<String> = psd_path.map(|p| p.value.clone());
        let file_path = Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value.as_deref(),
            run_timestamp,
            "drag-manifest",
        );
        let json = Self::sub_manifest_json("drag_layers", &build.entries)?;
        Self::write_sub_manifest(&file_path, &json, "drag")
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ManifestWriter {
    /// Create a new `ManifestWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Serialize a single `CameraTransformKeyframe` into its JSON object.
    ///
    /// Field order is intentional (human/AI readability): `frame` first, then
    /// `camera_timeline` (added later by `camera_manifest_json`), then
    /// `camera_zoom`, `camera_pointofinterest`, `camera_position`,
    /// `camera_orientation`.
    #[allow(dead_code)]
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

    /// Serialize the camera keyframes into a pretty-printed JSON document.
    ///
    /// Each keyframe in `camera_keyframes` carries a `camera_timeline` label
    /// (one of `camera_intro`, `camera_orbit_start`, `camera_orbit_end`,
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
                        serde_json::Value::String(
                            Self::classify_phase_name(tl, k.frame_index).to_owned(),
                        ),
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

    /// Serialize a sub-manifest (brush or drag) into a pretty-printed JSON document.
    fn sub_manifest_json(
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
    fn resolve_camera_output_file(
        output_path: Option<&FilePath>,
        psd_value: Option<&str>,
        run_timestamp: Option<&str>,
    ) -> PathBuf {
        Self::resolve_sub_manifest_output_file(
            output_path,
            psd_value,
            run_timestamp,
            "camera-manifest",
        )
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
        let is_dir = path.is_dir()
            || out.value.ends_with('/')
            || out.value.ends_with(std::path::MAIN_SEPARATOR);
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
    fn write_sub_manifest(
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

    /// Deserialize one layer entry of a scripting manifest into a `LayerManifest`.
    fn deserialize_layer(payload: &serde_json::Value) -> Result<LayerManifest, String> {
        let obj = payload
            .as_object()
            .ok_or_else(|| "layer is not an object".to_string())?;
        let bounds_obj = obj
            .get("bounds")
            .and_then(|v| v.as_object().cloned())
            .ok_or_else(|| "bounds".to_string())?;
        let x = Self::require_numeric(&bounds_obj, "x")?;
        let y = Self::require_numeric(&bounds_obj, "y")?;
        let width = Self::require_numeric(&bounds_obj, "width")?;
        let height = Self::require_numeric(&bounds_obj, "height")?;

        let visible_range_array = obj
            .get("visible_range")
            .and_then(|v| v.as_array().cloned())
            .ok_or_else(|| "visible_range".to_string())?;
        if visible_range_array.len() != 2 {
            return Err("Manifest layer visible_range must contain two frames".to_string());
        }
        let start_frame = Self::require_u64_in_array(&visible_range_array, 0)?;
        let end_frame = Self::require_u64_in_array(&visible_range_array, 1)?;

        let blend_mode = Self::optional_str_field(obj, "blend_mode", Some("normal"))?
            .unwrap_or_else(|| "normal".to_owned());
        let mask_texture_path = Self::optional_str_field(obj, "mask_texture_path", None)?;

        let id = Self::require_str(obj, "id")?;
        let name = Self::require_str(obj, "name")?;
        let sequence_folder = Self::require_str(obj, "sequence_folder")?;
        let animation_type = Self::require_str(obj, "animation_type")?;
        let motion = Self::require_str(obj, "motion")?;
        let source_direction = Self::require_str(obj, "source_direction")?;

        let visible = obj
            .get("visible")
            .map(|v| v.as_bool().unwrap_or(true))
            .unwrap_or(true);

        let duration = Self::require_numeric(obj, "duration")?;
        let clip_duration = Self::require_numeric(obj, "clip_duration")?;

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

    /// Resolve a u64 field from a JSON object.
    fn require_u64(
        obj: &serde_json::Map<String, serde_json::Value>,
        key: &str,
    ) -> Result<u64, String> {
        match obj.get(key) {
            Some(serde_json::Value::Number(n)) => n.as_u64().ok_or_else(|| {
                format!("Manifest layer field '{key}' must be u64, got number out of range")
            }),
            _ => Err(format!("Manifest layer field '{key}' must be u64")),
        }
    }

    /// Resolve an f64 field from a JSON object.
    fn require_f64(
        obj: &serde_json::Map<String, serde_json::Value>,
        key: &str,
    ) -> Result<f64, String> {
        match obj.get(key) {
            Some(serde_json::Value::Number(n)) => n
                .as_f64()
                .ok_or_else(|| format!("Manifest layer field '{key}' must be f64")),
            _ => Err(format!("Manifest layer field '{key}' must be f64")),
        }
    }

    /// Resolve a numeric field from a JSON object.
    fn require_numeric(
        obj: &serde_json::Map<String, serde_json::Value>,
        key: &str,
    ) -> Result<f64, String> {
        match obj.get(key) {
            Some(serde_json::Value::Number(n)) => n
                .as_f64()
                .ok_or_else(|| format!("Manifest layer field '{key}' must be number")),
            _ => Err(format!("Manifest layer field '{key}' must be number")),
        }
    }

    /// Resolve a required string field from a JSON object.
    fn require_str(
        obj: &serde_json::Map<String, serde_json::Value>,
        key: &str,
    ) -> Result<String, String> {
        match obj.get(key) {
            Some(serde_json::Value::String(s)) => Ok(s.clone()),
            Some(other) => Err(format!(
                "Manifest layer field '{key}' must be str, got {}",
                Self::type_name(other)
            )),
            None => Err(format!("Manifest layer field '{key}' must be str")),
        }
    }

    /// Resolve an optional string field, applying a default when absent/null.
    fn optional_str_field(
        obj: &serde_json::Map<String, serde_json::Value>,
        key: &str,
        default: Option<&str>,
    ) -> Result<Option<String>, String> {
        match obj.get(key) {
            None => Ok(default.map(str::to_owned)),
            Some(serde_json::Value::String(s)) => Ok(Some(s.clone())),
            Some(serde_json::Value::Null) => Ok(default.map(str::to_owned)),
            Some(other) => Err(format!(
                "Manifest layer field '{key}' must be str or None, got {}",
                Self::type_name(other)
            )),
        }
    }

    /// Resolve a u64 element at a fixed index of a JSON array.
    fn require_u64_in_array(array: &[serde_json::Value], index: usize) -> Result<u64, String> {
        match array.get(index) {
            Some(serde_json::Value::Number(n)) => n.as_u64().ok_or_else(|| {
                format!("Manifest layer field 'visible_range[{index}]' must be int")
            }),
            Some(other) => Err(format!(
                "Manifest layer field 'visible_range[{index}]' must be int, got {}",
                Self::type_name(other)
            )),
            None => Err("visible_range truncated".to_string()),
        }
    }

    /// Human-readable JSON type name for error messages.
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
}
