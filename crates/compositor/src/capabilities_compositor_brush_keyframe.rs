//! EffectCraft brush keyframe capability.
//!
//! Reads `brush-manifest.json` and animates the brush overlay image
//! (from `crates/shared/assets/brush.png`) using the motion and brush keyframes.
//! The brush overlay is imported as a layer and its position/opacity are keyframed.

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeVO, MotionKeyframeVO};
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
    ) -> Result<u32, CompositorDomainError> {
        self.animate_brush_from_manifest(ecproj_path, importer, manifest_path, fps)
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
    pub fn animate_brush_from_manifest(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<u32, CompositorDomainError> {
        // 1) Parse brush-manifest.json
        let brush_layers = self.parse_brush_manifest(manifest_path)?;

        // 2) Locate brush.png in shared assets
        let brush_asset = self.locate_brush_asset()?;

        // 3) Import brush.png as a layer
        let brush_layer_id = importer.import_media(
            ecproj_path,
            &brush_asset,
            "image",
            true, // add to comp
        )?;

        // 4) Enable switches (3D, motion blur)
        self.enable_brush_switches(ecproj_path, brush_layer_id)?;

        // 5) Apply keyframes from manifest
        for brush_layer in &brush_layers {
            // Apply motion keyframes (full position vec3).
            for mk in &brush_layer.motion_keyframes {
                let time = mk.frame as f64 / fps;
                self.apply_vec3_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform/position",
                    time,
                    [mk.x, mk.y, 0.0],
                )?;
            }

            // Apply brush keyframes (size and opacity).
            for bk in &brush_layer.brush_keyframes {
                let time = bk.frame as f64 / fps;
                // size -> transform.scale (vec3, uniform)
                self.apply_vec3_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform/scale",
                    time,
                    [bk.size, bk.size, 100.0],
                )?;
                // opacity
                self.apply_scalar_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform/opacity",
                    time,
                    bk.opacity * 100.0,
                )?;
            }
        }

        Ok(brush_layer_id)
    }

    fn apply_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": {value}}}"
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        );
        let _ = self.run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_vec3_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": [{},{},{}]}}",
            value[0], value[1], value[2]
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        );
        let _ = self.run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_scalar_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": {value}}}"
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        );
        let _ = self.run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn parse_brush_manifest(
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
            .and_then(|v| v.as_array())?
            .iter()
            .filter_map(|kf| {
                Some(BrushKeyframeVO::new(
                    kf.get("frame")?.as_i64()?,
                    kf.get("pressure")?.as_f64()?,
                    kf.get("size")?.as_f64()?,
                    kf.get("opacity")?.as_f64().unwrap_or(1.0),
                ))
            })
            .collect();

        Some(BrushLayerManifest {
            motion_keyframes: motion_kfs,
            brush_keyframes: brush_kfs,
        })
    }

    fn locate_brush_asset(&self) -> Result<PathBuf, CompositorDomainError> {
        let candidates = [
            PathBuf::from("crates/shared/assets/brush.png"),
            PathBuf::from("../../shared/assets/brush.png"),
            PathBuf::from("../shared/assets/brush.png"),
            PathBuf::from("./crates/shared/assets/brush.png"),
        ];

        for candidate in candidates {
            if candidate.exists() {
                return Ok(candidate);
            }
        }

        Err(CompositorDomainError::Validation(
            "brush.png not found in shared assets".to_owned(),
        ))
    }

    fn enable_brush_switches(
        &self,
        ecproj_path: &Path,
        layer_id: u32,
    ) -> Result<(), CompositorDomainError> {
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!("{{\"layers\": [{layer_id}], \"switch\": \"threeD\", \"value\": true}}"),
            ],
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.setSwitch",
                "--params",
                &format!(
                    "{{\"layers\": [{layer_id}], \"switch\": \"motionBlur\", \"value\": true}}"
                ),
            ],
        );
        Ok(())
    }

    fn run_effectcraft(
        &self,
        ecproj_path: &Path,
        args: &[&str],
    ) -> Result<Value, CompositorDomainError> {
        let mut cmd = Command::new("effectcraft-cli");
        cmd.arg("--project").arg(ecproj_path);
        cmd.args(args);
        if args.first().copied() == Some("exec") {
            cmd.arg("--save-as").arg(ecproj_path);
        }
        let output = cmd
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| {
                CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
            })?;
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli failed: {stderr}"
            )));
        }
        let stdout = String::from_utf8_lossy(&output.stdout);
        let trimmed = stdout.trim();
        if trimmed.is_empty() {
            return Ok(Value::Null);
        }
        serde_json::from_str(trimmed).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
            ))
        })
    }
}

#[derive(Debug)]
struct BrushLayerManifest {
    motion_keyframes: Vec<MotionKeyframeVO>,
    brush_keyframes: Vec<BrushKeyframeVO>,
}
