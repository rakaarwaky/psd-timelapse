//! EffectCraft brush keyframe capability.
//!
//! Reads `brush-manifest.json` and animates the brush overlay image
//! (from `crates/shared/assets/brush.png`) using the motion and brush keyframes.
//! The brush overlay is imported as a layer and its position, scale, and opacity are keyframed.

use std::path::Path;

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::BrushKeyframeOp;
pub use crate::taxonomy_compositor_vo::BrushLayerManifest;
use crate::taxonomy_compositor_vo::EffectcraftKeyframes;
use crate::utility_effectcraft_runner::{
    linear_position_keys, plan_brush_keyframes, run_effectcraft,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that animates brush overlay from brush-manifest.json.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftBrushKeyframe;

// ── Brush keyframe config: groups the parameters that were previously
//     passed individually (avoids clippy::too_many_arguments bypass).
pub struct BrushKeyframesConfig<'a> {
    pub ecproj_path: &'a Path,
    pub importer: &'a dyn ICompositorEffectcraftImporterProtocol,
    pub manifest_path: &'a Path,
    pub fps: f64,
    pub fit_transform: (f64, f64, f64),
    pub cross_axes: &'a std::collections::HashMap<String, f64>,
}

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
        cross_axes: &std::collections::HashMap<String, f64>,
    ) -> Result<u32, CompositorDomainError> {
        self.animate_brush_from_manifest(
            ecproj_path,
            importer,
            manifest_path,
            fps,
            fit_transform,
            cross_axes,
        )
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
    /// * `fit_transform` - `(fit_scale, offset_x, offset_y)` mapping document coordinates to output comp
    /// * `cross_axes` - Per-layer cross-axis sizes (comp px) for design-scalable brush ring
    ///
    /// # Returns
    /// The created brush overlay layer id, or `0` if the manifest contains no keyframes.
    fn animate_brush_from_manifest(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &std::collections::HashMap<String, f64>,
    ) -> Result<u32, CompositorDomainError> {
        let config = BrushKeyframesConfig {
            ecproj_path,
            importer,
            manifest_path,
            fps,
            fit_transform,
            cross_axes,
        };
        self.apply_brush_keyframes_with_runner(&config, &mut run_effectcraft)
    }

    /// Testable brush keyframing entry point accepting a command runner.
    pub fn apply_brush_keyframes_with_runner<F>(
        &self,
        config: &BrushKeyframesConfig<'_>,
        run_cmd: &mut F,
    ) -> Result<u32, CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<serde_json::Value, CompositorDomainError>,
    {
        let BrushKeyframesConfig {
            ecproj_path,
            importer,
            manifest_path,
            fps,
            fit_transform,
            cross_axes,
        } = config;
        let brush_layers = self.parse_brush_manifest(manifest_path)?;
        let ops = plan_brush_keyframes(&brush_layers, *fps, *fit_transform, cross_axes);
        if ops.is_empty() {
            if !brush_layers.is_empty() {
                tracing::warn!(
                    "Brush manifest {} has no keyframes; skipping brush overlay import",
                    manifest_path.display()
                );
            }
            return Ok(0);
        }

        let brush_asset = crate::utility_effectcraft_runner::locate_brush_asset()?;
        let brush_item_id = importer.import_media(ecproj_path, &brush_asset, "footage", false)?;
        let add_params = serde_json::json!({ "item": brush_item_id }).to_string();
        let add_res = run_cmd(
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

        self.enable_brush_switches_with_runner(ecproj_path, brush_layer_id, run_cmd)?;

        let mut position_times = Vec::new();
        for op in ops {
            match op {
                BrushKeyframeOp::Scalar {
                    path,
                    time_sec,
                    value,
                } => self.apply_scalar_keyframe_with_runner(
                    ecproj_path,
                    brush_layer_id,
                    path,
                    time_sec,
                    value,
                    run_cmd,
                )?,
                BrushKeyframeOp::Vec3 {
                    path,
                    time_sec,
                    value,
                } => {
                    self.apply_vec3_keyframe_with_runner(
                        ecproj_path,
                        brush_layer_id,
                        path,
                        time_sec,
                        value,
                        run_cmd,
                    )?;
                    if path == "transform/position" {
                        position_times.push(time_sec);
                    }
                }
            }
        }
        if !position_times.is_empty() {
            let params = linear_position_keys(brush_layer_id, position_times).to_string();
            run_cmd(
                ecproj_path,
                &["exec", "keys.interpolation", "--params", &params],
            )?;
        }

        Ok(brush_layer_id)
    }

    fn apply_vec3_keyframe_with_runner<F>(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
        run_cmd: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<serde_json::Value, CompositorDomainError>,
    {
        let params = serde_json::json!({
            "layer": layer_id,
            "path": prop_path,
            "time": time_sec,
            "value": [value[0], value[1], value[2]],
        })
        .to_string();
        run_cmd(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_scalar_keyframe_with_runner<F>(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: f64,
        run_cmd: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<serde_json::Value, CompositorDomainError>,
    {
        let params = serde_json::json!({
            "layer": layer_id,
            "path": prop_path,
            "time": time_sec,
            "value": value,
        })
        .to_string();
        run_cmd(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    /// Parse `brush-manifest.json` into typed layer entries.
    pub fn parse_brush_manifest(
        &self,
        path: &Path,
    ) -> Result<Vec<BrushLayerManifest>, CompositorDomainError> {
        EffectcraftKeyframes::parse_brush_manifest(path)
    }

    fn enable_brush_switches_with_runner<F>(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
        run_cmd: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&Path, &[&str]) -> Result<serde_json::Value, CompositorDomainError>,
    {
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches_cli(
            ecproj_path,
            layer_id,
            run_cmd,
        )?;
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches_cli(
            ecproj_path,
            layer_id,
            run_cmd,
        )
    }

    /// Enable `threeD` and `motionBlur` switches for a brush overlay layer
    /// using an injectable EffectCraft command executor. Delegates to the
    /// single shared `utility_effectcraft_three_d_camera` and
    /// `utility_effectcraft_motion_blur` modules.
    pub fn enable_brush_switches_with<F>(
        layer_id: u32,
        exec_fn: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            layer_id,
            &mut *exec_fn,
        )?;
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(layer_id, &mut *exec_fn)
    }
}
