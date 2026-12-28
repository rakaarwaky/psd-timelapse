//! EffectCraft drag keyframe capability.
//!
//! Reads `drag-manifest.json` and animates cursor overlay (cursor.png) dragging
//! over PSD layers that have drag keyframes. The cursor overlay follows the
//! drag path, and the PSD layers are repositioned to their drag targets.

use std::collections::HashMap;
use std::path::Path;

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::EffectcraftKeyframes;
use crate::utility_effectcraft_runner::{
    keyframe_scalar_params, keyframe_vec3_params, linear_position_keys, locate_cursor_asset,
    parse_effectcraft_layer_id, run_effectcraft,
};
use serde_json::Value;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies drag keyframes from drag-manifest.json.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftDragKeyframe;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftDragKeyframeProtocol for CapabilitiesCompositorEffectcraftDragKeyframe {
    fn apply_drag_keyframes(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        layer_mapping: &HashMap<String, u32>,
        manifest_path: &Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        Self::apply_drag_keyframes_with_runner(
            ecproj_path,
            importer,
            layer_mapping,
            manifest_path,
            fps,
            fit_transform,
            run_effectcraft,
        )
    }
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftDragKeyframe {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Apply all drag keyframes from `drag-manifest.json` using a caller-supplied
    /// EffectCraft CLI runner.
    ///
    /// Imports `crates/shared/assets/cursor.png` once when any drag layer has
    /// keyframes, adds it to the active composition, enables 3D and motion-blur
    /// switches, renames the cursor layer to "cursor", and keyframes both the
    /// dragged layer's `transform/position` and the cursor overlay's
    /// `transform/position` + `transform/opacity`.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the manifest is invalid, a layer
    /// id is missing from `layer_mapping`, `cursor.png` cannot be located, or
    /// any EffectCraft invocation fails.
    pub fn apply_drag_keyframes_with_runner<F>(
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        layer_mapping: &HashMap<String, u32>,
        manifest_path: &Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
        mut run_ec: F,
    ) -> Result<HashMap<String, u32>, CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<Value, CompositorDomainError>,
    {
        let (fit_scale, offset_x, offset_y) = fit_transform;
        let drag_layers = EffectcraftKeyframes::parse_drag_manifest_layers(manifest_path)?;

        // Validate every referenced layer up front before importing cursor.png.
        let mut resolved_targets = Vec::with_capacity(drag_layers.len());
        for entry in drag_layers {
            let target_ec_layer = layer_mapping.get(&entry.layer_id).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "drag manifest references unknown layer id: {}",
                    entry.layer_id
                ))
            })?;
            resolved_targets.push((*target_ec_layer, entry));
        }

        let mut cursor_layer_ids: HashMap<String, u32> = HashMap::new();
        let has_keyframes = resolved_targets
            .iter()
            .any(|(_, entry)| !entry.drag_keyframes.is_empty());
        if !has_keyframes {
            return Ok(cursor_layer_ids);
        }

        // Import cursor.png once as footage and add it above the PSD layers.
        let cursor_asset = locate_cursor_asset()?;
        let cursor_item_id = importer
            .import_media(ecproj_path, &cursor_asset, "footage", false)
            .map_err(|e| match e {
                CompositorDomainError::Validation(msg) => {
                    CompositorDomainError::Validation(format!("cursor.png: {msg}"))
                }
                other => other,
            })?;
        let add_params = format!("{{\"item\": {cursor_item_id}}}");
        let add_res = run_ec(
            ecproj_path,
            &["exec", "layer.addItem", "--params", &add_params],
        )?;
        let cursor_layer_id = parse_effectcraft_layer_id(&add_res).ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft cursor layer.addItem returned no layer id".to_owned(),
            )
        })?;
        Self::enable_cursor_switches(ecproj_path, cursor_layer_id, &mut run_ec)?;

        let mut raw_windows: Vec<(u64, u64)> = Vec::new();
        let mut cursor_times = Vec::new();
        for (target_ec_layer, entry) in resolved_targets {
            if entry.drag_keyframes.is_empty() {
                continue;
            }
            let mut min_frame = u64::MAX;
            let mut max_frame = 0_u64;

            let mut times = Vec::new();
            for kf in &entry.drag_keyframes {
                let time = kf.frame as f64 / fps;
                let pos = [
                    offset_x + kf.x * fit_scale,
                    offset_y + kf.y * fit_scale,
                    0.0,
                ];
                // Animate the target layer position (full 2D vec3).
                Self::apply_keyframe_with(
                    ecproj_path,
                    target_ec_layer,
                    "transform/position",
                    time,
                    &pos,
                    &mut run_ec,
                )?;
                // Animate the cursor overlay position along the same drag path.
                Self::apply_keyframe_with(
                    ecproj_path,
                    cursor_layer_id,
                    "transform/position",
                    time,
                    &pos,
                    &mut run_ec,
                )?;
                times.push(time);
                min_frame = min_frame.min(kf.frame);
                max_frame = max_frame.max(kf.frame);
            }

            let params = linear_position_keys(target_ec_layer, times.iter().copied()).to_string();
            run_ec(
                ecproj_path,
                &["exec", "keys.interpolation", "--params", &params],
            )?;
            cursor_times.extend(times);
            raw_windows.push((min_frame, max_frame));
            cursor_layer_ids.insert(entry.layer_id, cursor_layer_id);
        }

        for times in cursor_times.chunks(256) {
            let params = linear_position_keys(cursor_layer_id, times.iter().copied()).to_string();
            run_ec(
                ecproj_path,
                &["exec", "keys.interpolation", "--params", &params],
            )?;
        }

        for (first_frame, last_frame) in EffectcraftKeyframes::coalesce_drag_windows(&raw_windows) {
            if first_frame > 0 {
                Self::apply_scalar_keyframe_with(
                    ecproj_path,
                    cursor_layer_id,
                    "transform/opacity",
                    (first_frame - 1) as f64 / fps,
                    0.0,
                    &mut run_ec,
                )?;
            }
            Self::apply_scalar_keyframe_with(
                ecproj_path,
                cursor_layer_id,
                "transform/opacity",
                first_frame as f64 / fps,
                100.0,
                &mut run_ec,
            )?;
            if last_frame > first_frame {
                Self::apply_scalar_keyframe_with(
                    ecproj_path,
                    cursor_layer_id,
                    "transform/opacity",
                    last_frame as f64 / fps,
                    100.0,
                    &mut run_ec,
                )?;
            }
            Self::apply_scalar_keyframe_with(
                ecproj_path,
                cursor_layer_id,
                "transform/opacity",
                (last_frame + 1) as f64 / fps,
                0.0,
                &mut run_ec,
            )?;
        }

        Ok(cursor_layer_ids)
    }

    fn apply_keyframe_with<F>(
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: &[f64; 3],
        run_ec: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<Value, CompositorDomainError>,
    {
        let params = keyframe_vec3_params(layer_id, prop_path, time_sec, *value).to_string();
        run_ec(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_scalar_keyframe_with<F>(
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: f64,
        run_ec: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<Value, CompositorDomainError>,
    {
        let params = keyframe_scalar_params(layer_id, prop_path, time_sec, value).to_string();
        run_ec(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    /// Enable the cursor layer's threeD + motionBlur switches and rename it
    /// to "cursor", via the CLI runner.
    fn enable_cursor_switches<F>(
        ecproj_path: &Path,
        layer_id: u32,
        run_ec: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<Value, CompositorDomainError>,
    {
        // 3D-camera switches go through the single shared module.
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches_cli(
            ecproj_path,
            layer_id,
            run_ec,
        )?;
        // motion-blur switch goes through the sibling module.
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches_cli(
            ecproj_path,
            layer_id,
            run_ec,
        )?;
        // Cursor-specific rename: the cursor layer becomes "cursor".
        let rename_params = serde_json::json!({ "layer": layer_id, "name": "cursor" }).to_string();
        run_ec(
            ecproj_path,
            &["exec", "layer.rename", "--params", &rename_params],
        )?;
        Ok(())
    }
}
