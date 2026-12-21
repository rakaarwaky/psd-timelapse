//! EffectCraft brush keyframe capability.
//!
//! Reads `brush-manifest.json` and animates the brush overlay image
//! (from `crates/shared/assets/brush.png`) using the motion and brush keyframes.
//! The brush overlay is imported as a layer and its position/opacity are keyframed.

use std::path::Path;

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeVO, MotionKeyframeVO};
use crate::utility_effectcraft_runner::run_effectcraft;
use serde_json::Value;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that animates brush overlay from brush-manifest.json.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftBrushKeyframe;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

// One line at 101 cols: the AES403 block-order scan matches the
// `impl I…Protocol for …` header per line and misses a wrapped `for`.
#[rustfmt::skip]
impl ICompositorEffectcraftBrushKeyframeProtocol for CapabilitiesCompositorEffectcraftBrushKeyframe {
    fn apply_brush_keyframes(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
    ) -> Result<u32, CompositorDomainError> {
        self.animate_brush_from_manifest(ecproj_path, importer, manifest_path, fps, fit_transform)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftBrushKeyframe {
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Import brush.png and apply all keyframes from brush-manifest.json.
    ///
    /// # Arguments
    /// * `ecproj_path` - Path to EffectCraft project
    /// * `importer` - Importer capability to import brush.png
    /// * `manifest_path` - Path to brush-manifest.json
    /// * `fps` - Frame rate
    ///
    /// # Returns
    /// The created brush overlay layer id.
    fn animate_brush_from_manifest(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
    ) -> Result<u32, CompositorDomainError> {
        let (fit_scale, offset_x, offset_y) = fit_transform;
        // 1) Parse brush-manifest.json
        let brush_layers = self.parse_brush_manifest(manifest_path)?;

        // 2) Locate brush.png in shared assets
        let brush_asset = crate::utility_effectcraft_runner::locate_brush_asset()?;

        // 3) Import brush.png as footage and add to comp
        let brush_item_id = importer.import_media(ecproj_path, &brush_asset, "footage", false)?;
        let add_params = serde_json::json!({ "item": brush_item_id }).to_string();
        let add_res = run_effectcraft(
            ecproj_path,
            &["exec", "layer.addItem", "--params", &add_params],
        )?;
        let brush_layer_id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(
            &add_res,
        )
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft brush layer.addItem returned no layer id".to_owned(),
            )
        })?;

        // 4) Enable switches (3D, motion blur)
        self.enable_brush_switches(ecproj_path, brush_layer_id)?;

        // 5) Apply keyframes from manifest
        for brush_layer in &brush_layers {
            // Apply motion keyframes (full position vec3).
            for mk in &brush_layer.motion_keyframes {
                let time = mk.frame as f64 / fps;
                self.apply_vec3_keyframe(
                    ecproj_path,
                    brush_layer_id,
                    "transform/position",
                    time,
                    [
                        offset_x + mk.x * fit_scale,
                        offset_y + mk.y * fit_scale,
                        0.0,
                    ],
                )?;
            }

            // Apply brush keyframes (size and opacity).
            for bk in &brush_layer.brush_keyframes {
                let time = bk.frame as f64 / fps;
                // size -> transform.scale (vec3, uniform)
                self.apply_vec3_keyframe(
                    ecproj_path,
                    brush_layer_id,
                    "transform/scale",
                    time,
                    [bk.size * fit_scale, bk.size * fit_scale, 100.0],
                )?;
                // opacity
                self.apply_scalar_keyframe(
                    ecproj_path,
                    brush_layer_id,
                    "transform/opacity",
                    time,
                    bk.opacity * 100.0,
                )?;
            }
        }

        Ok(brush_layer_id)
    }

    fn apply_vec3_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
    ) -> Result<(), CompositorDomainError> {
        let params = serde_json::json!({
            "layer": layer_id,
            "path": prop_path,
            "time": time_sec,
            "value": [value[0], value[1], value[2]],
        })
        .to_string();
        run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_scalar_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = serde_json::json!({
            "layer": layer_id,
            "path": prop_path,
            "time": time_sec,
            "value": value,
        })
        .to_string();
        run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    /// Parse `brush-manifest.json` into typed layer entries.
    pub fn parse_brush_manifest(
        &self,
        path: &Path,
    ) -> Result<Vec<BrushLayerManifest>, CompositorDomainError> {
        let content = std::fs::read_to_string(path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read brush manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid brush manifest JSON: {e}"))
        })?;

        let layers = value
            .get("brush_layers")
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation("brush_layers array not found".to_owned())
            })?
            .iter()
            .filter_map(|layer| self.parse_brush_layer(layer))
            .collect();

        Ok(layers)
    }

    fn parse_brush_layer(&self, layer: &Value) -> Option<BrushLayerManifest> {
        let motion_kfs = layer
            .get("motion_keyframes")
            .and_then(|v| v.as_array())?
            .iter()
            .filter_map(|kf| {
                Some(MotionKeyframeVO::new(
                    kf.get("frame")?.as_i64()?,
                    kf.get("x")?.as_f64()?,
                    kf.get("y")?.as_f64()?,
                    kf.get("opacity")?.as_f64().unwrap_or(1.0),
                ))
            })
            .collect();

        let brush_kfs = layer
            .get("brush_keyframes")
            .and_then(|v| v.as_array())
            .map(|arr| {
                arr.iter()
                    .filter_map(|kf| {
                        Some(BrushKeyframeVO::new(
                            kf.get("frame")?.as_i64()?,
                            kf.get("pressure").and_then(|v| v.as_f64()).unwrap_or(1.0),
                            kf.get("size").and_then(|v| v.as_f64()).unwrap_or(100.0),
                            kf.get("opacity").and_then(|v| v.as_f64()).unwrap_or(1.0),
                        ))
                    })
                    .collect()
            })
            .unwrap_or_default();

        Some(BrushLayerManifest {
            motion_keyframes: motion_kfs,
            brush_keyframes: brush_kfs,
        })
    }

    /// Enable `threeD` and `motionBlur` switches for a brush overlay layer
    /// using an injectable EffectCraft command executor.
    pub fn enable_brush_switches_with<F>(
        layer_id: u32,
        mut exec_fn: F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        for switch in ["threeD", "motionBlur"] {
            exec_fn(
                "layer.setSwitch",
                serde_json::json!({
                    "layer": layer_id,
                    "switch": switch,
                    "value": true,
                }),
            )
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "failed to enable {switch} switch on brush layer {layer_id}: {e}"
                ))
            })?;
        }
        Ok(())
    }

    fn enable_brush_switches(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
    ) -> Result<(), CompositorDomainError> {
        Self::enable_brush_switches_with(layer_id, |cmd, params| {
            let params_str = params.to_string();
            run_effectcraft(ecproj_path, &["exec", cmd, "--params", &params_str])
        })
    }
}

/// Parsed entry from `brush-manifest.json`.
#[derive(Debug)]
pub struct BrushLayerManifest {
    /// Motion keyframes (`frame`, `x`, `y`, `pressure`).
    pub motion_keyframes: Vec<MotionKeyframeVO>,
    /// Brush keyframes (`frame`, `size`, `opacity`).
    pub brush_keyframes: Vec<BrushKeyframeVO>,
}
