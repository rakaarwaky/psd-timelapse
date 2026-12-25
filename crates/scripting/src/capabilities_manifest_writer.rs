//! Manifest writer capability: builds and persists `ScriptingManifest` JSON artifacts.

use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};

use psd_shared::taxonomy_common_vo::{FilePath, FrameRate, Rect2D};
use psd_shared::taxonomy_path_vo::ManifestPathVO;
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_shared::utility_common_filesystem::manifest_timestamp;

use crate::contract_scripting_protocol::IManifestWriterProtocol;
use crate::taxonomy_scripting_constant::DEFAULT_FPS;
use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    CanvasVO, LayerManifest, LayerVO, RevealStyleVO, ScriptingManifest, TimelineAction,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Infrastructure writer implementation for Scripting manifests (FR-SCRIPTING-004).
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesManifestWriter;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IManifestWriterProtocol for CapabilitiesManifestWriter {
    fn generate_manifest(
        &self,
        timeline: &TimelineEntity,
        layers: &[LayerVO],
        canvas: Option<(f64, f64)>,
        psd_path: Option<&str>,
        fps: Option<FrameRate>,
    ) -> Result<ScriptingManifest, ScriptingError> {
        let fps_val = fps.map_or(DEFAULT_FPS, |rate| rate.fps);
        let total_duration = timeline.duration().max(timeline.total_duration());
        let total_frames = round_frames(total_duration, fps_val);
        let effective_psd_path = psd_path.filter(|value| !value.is_empty());

        let layers_by_id: HashMap<&str, &LayerVO> = layers
            .iter()
            .map(|layer| (layer.layer_id.value.as_str(), layer))
            .collect();

        let grouped = Self::actions_by_layer(timeline.actions());
        let mut manifests = Vec::with_capacity(grouped.len());
        for (layer_id, actions) in grouped {
            if !actions.is_empty() {
                manifests.push(Self::build_layer_manifest(
                    &layer_id,
                    &actions,
                    &layers_by_id,
                    fps_val,
                    total_frames,
                    total_duration,
                )?);
            }
        }

        Ok(ScriptingManifest {
            canvas: canvas.map(|(w, h)| CanvasVO {
                width: w,
                height: h,
            }),
            psd_path: effective_psd_path.map(str::to_owned),
            total_frames,
            fps: fps_val,
            duration_seconds: round_3(total_duration),
            layers: manifests,
        })
    }

    fn create_scripting_manifest(
        &self,
        manifest: &ScriptingManifest,
        output_path: Option<&ManifestPathVO>,
        psd_path: Option<&str>,
    ) -> Result<FilePath, ScriptingError> {
        let file_path = Self::resolve_output_file(output_path, psd_path);
        if let Some(parent) = file_path.parent().filter(|p| !p.as_os_str().is_empty()) {
            fs::create_dir_all(parent).map_err(|error| {
                ScriptingError::scripting_manifest(format!(
                    "failed to create manifest directory '{}': {error}",
                    parent.display()
                ))
            })?;
        }
        let json = manifest.to_json().map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to serialize scripting manifest: {error}"
            ))
        })?;
        fs::write(&file_path, json).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to write scripting manifest '{}': {error}",
                file_path.display()
            ))
        })?;
        Ok(FilePath::from(file_path))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

/// Return the filesystem-safe sequence-folder name for one layer.
#[must_use]
pub fn slugify_layer_id(layer_id: &str) -> String {
    layer_id.replace([' ', '/'], "_").to_lowercase()
}

fn round_frames(seconds: f64, fps: f64) -> u64 {
    let raw = (seconds * fps).round_ties_even();
    if raw <= 0.0 || !raw.is_finite() {
        0
    } else {
        raw as u64
    }
}

fn round_3(value: f64) -> f64 {
    (value * 1000.0).round_ties_even() / 1000.0
}

impl CapabilitiesManifestWriter {
    /// Create a new `CapabilitiesManifestWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn actions_by_layer(actions: &[TimelineAction]) -> Vec<(String, Vec<&TimelineAction>)> {
        let mut ordered: Vec<(String, Vec<&TimelineAction>)> = Vec::new();
        for action in actions {
            if let Some((_, group)) = ordered.iter_mut().find(|(id, _)| id == &action.layer_id) {
                group.push(action);
            } else {
                ordered.push((action.layer_id.clone(), vec![action]));
            }
        }
        ordered
    }

    fn build_layer_manifest(
        layer_id: &str,
        actions: &[&TimelineAction],
        layers_by_id: &HashMap<&str, &LayerVO>,
        fps: f64,
        total_frames: u64,
        total_duration: f64,
    ) -> Result<LayerManifest, ScriptingError> {
        let Some(first) = actions.first().copied() else {
            return Err(ScriptingError::scripting_manifest(format!(
                "layer '{layer_id}' appears in the input layers slice but has no timeline actions"
            )));
        };
        let Some(layer) = layers_by_id.get(layer_id) else {
            return Err(ScriptingError::scripting_manifest(format!(
                "timeline references layer '{layer_id}', which is missing from the input layers slice"
            )));
        };
        let bounds = Rect2D {
            x: layer.bounds.x,
            y: layer.bounds.y,
            width: layer.bounds.width,
            height: layer.bounds.height,
        };

        let anim_type = first.reveal_style.as_str().to_owned();
        let folder_name = slugify_layer_id(layer_id);
        let (start_frame, end_frame, layer_duration, clip_duration) =
            if first.reveal_style == RevealStyleVO::None {
                (0, total_frames, total_duration, 0.0)
            } else {
                Self::animated_window(actions, fps)
            };

        let source_direction = first.source_direction.as_str().to_owned();
        // `LayerManifest.motion` stays a `String` (frozen JSON contract):
        // render the internal `Option<MotionAxis>` via `as_str`.
        let motion = match first.motion {
            Some(axis) => axis.as_str().to_owned(),
            None => String::new(),
        };

        let name = layer.display_name().to_owned();
        let visible = layer.is_visible;
        let blend_mode = layer.blend_mode.as_str().to_owned();
        let mask_texture_path = layer.mask_texture_path.clone();

        Ok(LayerManifest {
            id: layer_id.to_owned(),
            name,
            bounds,
            visible,
            sequence_folder: format!("{folder_name}/"),
            animation_type: anim_type,
            motion,
            source_direction,
            visible_range: (start_frame, end_frame),
            duration: round_3(layer_duration),
            clip_duration: round_3(clip_duration),
            blend_mode,
            mask_texture_path,
        })
    }

    fn animated_window(actions: &[&TimelineAction], fps: f64) -> (u64, u64, f64, f64) {
        let min_start = actions
            .iter()
            .map(|action| action.start_time)
            .fold(f64::INFINITY, f64::min);
        let reveal_end = actions
            .iter()
            .map(|action| action.start_time + action.duration)
            .fold(f64::NEG_INFINITY, f64::max);
        let clip_duration = actions
            .iter()
            .map(|action| action.clip_duration)
            .fold(0.0_f64, f64::max);
        let window_end = reveal_end + clip_duration;
        (
            round_frames(min_start, fps),
            round_frames(window_end, fps),
            reveal_end - min_start,
            clip_duration,
        )
    }

    fn resolve_output_file(
        output_path: Option<&ManifestPathVO>,
        psd_path: Option<&str>,
    ) -> PathBuf {
        let file_stem = psd_path
            .filter(|value| !value.is_empty())
            .and_then(|psd| Path::new(psd).file_stem().and_then(|s| s.to_str()));

        let Some(path_vo) = output_path else {
            if let Some(stem) = file_stem {
                return XDGPaths::psd_output_dir(stem, None)
                    .join("manifest")
                    .join("scripting-manifest.json");
            }
            return XDGPaths::manifest_dir()
                .join(format!("scripting-manifest-{}.json", manifest_timestamp()));
        };

        let path = Path::new(&path_vo.value);
        let is_dir = path.is_dir()
            || path_vo.value.ends_with('/')
            || path_vo.value.ends_with(std::path::MAIN_SEPARATOR);
        if is_dir {
            let filename = match file_stem {
                Some(stem) => format!("scripting-manifest-{stem}.json"),
                None => format!("scripting-manifest-{}.json", manifest_timestamp()),
            };
            return path.join(filename);
        }
        path.to_path_buf()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::SourceDirection;

    #[test]
    fn build_layer_manifest_error_messages() {
        let layer = LayerVO::new("l1", "L1");
        let mut layers_by_id: HashMap<&str, &LayerVO> = HashMap::new();
        layers_by_id.insert("l1", &layer);
        let err = CapabilitiesManifestWriter::build_layer_manifest(
            "l1",
            &[],
            &layers_by_id,
            30.0,
            1,
            10.0,
        )
        .unwrap_err();
        assert!(
            err.to_string()
                .contains("appears in the input layers slice but has no timeline actions")
        );

        let empty: HashMap<&str, &LayerVO> = HashMap::new();
        let action = TimelineAction {
            layer_id: "l1".to_owned(),
            start_time: 1.0,
            duration: 1.0,
            reveal_style: RevealStyleVO::None,
            motion: None,
            source_direction: SourceDirection::Center,
            clip_duration: 0.0,
        };
        let err = CapabilitiesManifestWriter::build_layer_manifest(
            "l1",
            &[&action],
            &empty,
            30.0,
            1,
            10.0,
        )
        .unwrap_err();
        assert!(err.to_string().contains("timeline references layer"));
        assert!(
            err.to_string()
                .contains("missing from the input layers slice")
        );
    }
}
