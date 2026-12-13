//! Manifest writer capability: builds and persists `ScriptingManifest` JSON artifacts.

use std::fs;
use std::path::{Path, PathBuf};

use psd_shared::taxonomy_common_vo::{FilePath, FrameRate};
use psd_shared::taxonomy_path_vo::ManifestPathVO;
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_shared::utility_common_filesystem::manifest_timestamp;

use crate::contract_scripting_protocol::IManifestWriterProtocol;
use crate::taxonomy_manifest_vo::{LayerManifest, ScriptingManifest};
use crate::taxonomy_scripting_constant::DEFAULT_FPS;
use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{ManifestContextVO, RevealStyleVO, TimelineAction};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Infrastructure writer implementation for Scripting manifests (FR-SCRIPTING-004).
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesScriptingManifestWriter;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IManifestWriterProtocol for CapabilitiesScriptingManifestWriter {
    fn generate_manifest(
        &self,
        timeline: &TimelineEntity,
        context: &ManifestContextVO,
        fps: Option<FrameRate>,
        psd_path: Option<&str>,
    ) -> Result<ScriptingManifest, ScriptingError> {
        let fps_val = fps.map_or(DEFAULT_FPS, |rate| rate.fps);
        let total_duration = timeline.duration().max(timeline.total_duration());
        let mut resolved = context.clone();
        resolved.fps = fps_val;
        resolved.total_frames = round_frames(total_duration, fps_val);
        resolved.total_duration = total_duration;

        let grouped = Self::actions_by_layer(timeline.actions().as_slice());
        let mut layers = Vec::with_capacity(grouped.len());
        for (layer_id, actions) in grouped {
            if !actions.is_empty() {
                layers.push(Self::build_layer_manifest(&layer_id, &actions, &resolved)?);
            }
        }

        Ok(ScriptingManifest {
            psd_path: psd_path.map(str::to_owned),
            total_frames: resolved.total_frames,
            fps: resolved.fps,
            duration_seconds: round_3(resolved.total_duration),
            layers,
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

impl CapabilitiesScriptingManifestWriter {
    /// Create a new `CapabilitiesScriptingManifestWriter`.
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
        resolved: &ManifestContextVO,
    ) -> Result<LayerManifest, ScriptingError> {
        let Some(first) = actions.first().copied() else {
            return Err(ScriptingError::scripting_manifest(format!(
                "missing timeline actions for layer '{layer_id}'"
            )));
        };
        let Some(&bounds) = resolved.layer_bounds.get(layer_id) else {
            return Err(ScriptingError::scripting_manifest(format!(
                "missing layer_bounds entry for layer '{layer_id}'"
            )));
        };

        let anim_type = first.reveal_style.as_str().to_owned();
        let folder_name = slugify_layer_id(layer_id);
        let (start_frame, end_frame, layer_duration, clip_duration) =
            if first.reveal_style == RevealStyleVO::None {
                Self::static_window(resolved)
            } else {
                Self::animated_window(actions, resolved)
            };

        let source_direction = if first.source_direction.is_empty() {
            "center".to_owned()
        } else {
            first.source_direction.clone()
        };

        let blend_mode = resolved
            .blend_modes
            .as_ref()
            .and_then(|map| map.get(layer_id))
            .cloned()
            .unwrap_or_else(|| "normal".to_owned());

        let mask_texture_path = resolved
            .mask_paths
            .as_ref()
            .and_then(|map| map.get(layer_id))
            .cloned();

        Ok(LayerManifest {
            id: layer_id.to_owned(),
            name: Self::display_name(layer_id, resolved),
            bounds,
            visible: Self::is_visible(layer_id, resolved),
            sequence_folder: format!("{folder_name}/"),
            animation_type: anim_type,
            motion: first.motion.clone(),
            source_direction,
            visible_range: (start_frame, end_frame),
            duration: round_3(layer_duration),
            clip_duration: round_3(clip_duration),
            blend_mode,
            mask_texture_path,
        })
    }

    fn display_name(layer_id: &str, resolved: &ManifestContextVO) -> String {
        resolved
            .names
            .as_ref()
            .and_then(|names| names.get(layer_id))
            .cloned()
            .unwrap_or_else(|| layer_id.to_owned())
    }

    fn is_visible(layer_id: &str, resolved: &ManifestContextVO) -> bool {
        resolved
            .visibility
            .as_ref()
            .and_then(|vis| vis.get(layer_id))
            .copied()
            .unwrap_or(true)
    }

    fn static_window(resolved: &ManifestContextVO) -> (u64, u64, f64, f64) {
        (0, resolved.total_frames, resolved.total_duration, 0.0)
    }

    fn animated_window(
        actions: &[&TimelineAction],
        resolved: &ManifestContextVO,
    ) -> (u64, u64, f64, f64) {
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
            round_frames(min_start, resolved.fps),
            round_frames(window_end, resolved.fps),
            reveal_end - min_start,
            clip_duration,
        )
    }

    fn resolve_output_file(
        output_path: Option<&ManifestPathVO>,
        psd_path: Option<&str>,
    ) -> PathBuf {
        let Some(path_vo) = output_path else {
            return Self::default_manifest_file(psd_path);
        };
        let path = Path::new(&path_vo.value);
        if path.is_dir() {
            return Self::directory_manifest_file(path, psd_path);
        }
        path.to_path_buf()
    }

    fn default_manifest_file(psd_path: Option<&str>) -> PathBuf {
        if let Some(psd) = psd_path.filter(|value| !value.is_empty())
            && let Some(stem) = Path::new(psd).file_stem().and_then(|s| s.to_str())
        {
            return XDGPaths::psd_output_dir(stem, None)
                .join("manifest")
                .join("scripting-manifest.json");
        }
        XDGPaths::manifest_dir().join(format!("scripting-manifest-{}.json", manifest_timestamp()))
    }

    fn directory_manifest_file(directory: &Path, psd_path: Option<&str>) -> PathBuf {
        if let Some(psd) = psd_path.filter(|value| !value.is_empty())
            && let Some(stem) = Path::new(psd).file_stem().and_then(|s| s.to_str())
        {
            return directory.join(format!("scripting-manifest-{stem}.json"));
        }
        directory.join(format!("scripting-manifest-{}.json", manifest_timestamp()))
    }
}
