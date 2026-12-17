//! EffectCraft brush keyframe capability.
//!
//! Reads `brush-manifest.json` and animates the brush overlay image
//! (from `crates/shared/assets/brush.png`) using the motion and brush keyframes.
//! The brush overlay is imported as a layer and its position/opacity are keyframed.

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftKeyframeProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeVO, MotionKeyframeVO};
use serde_json::Value;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that animates brush overlay from brush-manifest.json.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftBrushKeyframe;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftBrushKeyframeProtocol for CapabilitiesCompositorEffectcraftBrushKeyframe {
    fn apply_brush_keyframes(
        &self,
        ecproj_path: &Path,
        keyframe: &dyn ICompositorEffectcraftKeyframeProtocol,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<u32, CompositorDomainError> {
        self.animate_brush_from_manifest(ecproj_path, importer, keyframe, manifest_path, fps)
            .map(|info| info.layer_id)
    }
}

impl CapabilitiesCompositorEffectcraftBrushKeyframe {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Import brush.png and apply all keyframes from brush-manifest.json.
    ///
    /// # Arguments
    /// * `ecproj_path` - Path to EffectCraft project
    /// * `importer` - Importer capability to import brush.png
    /// * `keyframe` - Keyframe capability to apply animations
    /// * `manifest_path` - Path to brush-manifest.json
    /// * `fps` - Frame rate
    ///
    /// # Returns
    /// BrushLayerInfo with the created brush overlay layer id.
    pub fn animate_brush_from_manifest(
        &self,
        ecproj_path: &Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        keyframe: &dyn ICompositorEffectcraftKeyframeProtocol,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<BrushLayerInfo, CompositorDomainError> {
        // 1) Parse brush-manifest.json
        let manifest = self.parse_brush_manifest(manifest_path)?;
        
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
        for brush_layer in &manifest.brush_layers {
            // Apply motion keyframes (position x, y)
            for mk in &brush_layer.motion_keyframes {
                let time = mk.frame as f64 / fps;
                keyframe.apply_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform.position[0]",
                    time,
                    mk.x,
                )?;
                keyframe.apply_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform.position[1]",
                    time,
                    mk.y,
                )?;
            }
            
            // Apply brush keyframes (size and opacity)
            for bk in &brush_layer.brush_keyframes {
                let time = bk.frame as f64 / fps;
                // size -> transform.scale
                keyframe.apply_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform.scale[0]",
                    time,
                    bk.size,
                )?;
                keyframe.apply_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform.scale[1]",
                    time,
                    bk.size,
                )?;
                // opacity
                keyframe.apply_keyframe(
                    ecproj_path,
                    &brush_layer_id.to_string(),
                    "transform.opacity",
                    time,
                    bk.opacity,
                )?;
            }
        }
        
        Ok(BrushLayerInfo {
            layer_id: brush_layer_id,
            asset_path: brush_asset,
        })
    }
    
    fn parse_brush_manifest(&self, path: &Path) -> Result<BrushManifest, CompositorDomainError> {
        let content = std::fs::read_to_string(path)
            .map_err(|e| CompositorDomainError::Validation(format!("Failed to read brush manifest: {e}")))?;
        let value: Value = serde_json::from_str(&content)
            .map_err(|e| CompositorDomainError::Validation(format!("Invalid brush manifest JSON: {e}")))?;
        
        let layers = value
            .get("brush_layers")
            .and_then(|v| v.as_array())
            .ok_or_else(|| CompositorDomainError::Validation("brush_layers array not found".to_owned()))?
            .iter()
            .filter_map(|layer| self.parse_brush_layer(layer))
            .collect();
        
        Ok(BrushManifest { brush_layers: layers })
    }
    
    fn parse_brush_layer(&self, layer: &Value) -> Option<BrushLayerManifest> {
        let layer_id = layer.get("layer_id")?.as_str()?.to_owned();
        let name = layer.get("name")?.as_str()?.to_owned();
        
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
            layer_id,
            name,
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
            "brush.png not found in shared assets".to_owned()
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
                &format!("{{\"layers\": [{layer_id}], \"switch\": \"motionBlur\", \"value\": true}}"),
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
            .map_err(|e| CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}")))?;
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

// Supporting types for parsing manifest
#[derive(Debug)]
struct BrushManifest {
    brush_layers: Vec<BrushLayerManifest>,
}

#[derive(Debug)]
#[allow(dead_code)]
struct BrushLayerManifest {
    layer_id: String,
    name: String,
    motion_keyframes: Vec<MotionKeyframeVO>,
    brush_keyframes: Vec<BrushKeyframeVO>,
}

#[derive(Debug, Clone)]
pub struct BrushLayerInfo {
    pub layer_id: u32,
    pub asset_path: PathBuf,
}
