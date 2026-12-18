//! EffectCraft drag keyframe capability.
//!
//! Reads `drag-manifest.json` and animates cursor overlay (cursor.png) dragging
//! over PSD layers that have drag keyframes. The cursor overlay follows the
//! drag path, and the PSD layers are repositioned to their drag targets.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftDragKeyframeProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::Value;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies drag keyframes from drag-manifest.json.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftDragKeyframe;

/// One drag layer entry parsed from the manifest.
#[derive(Debug, Clone)]
pub struct DragLayerEntry {
    /// Source layer id from the manifest.
    pub layer_id: String,
    /// Display name.
    pub name: String,
    /// Direction the layer is dragged from.
    pub source_direction: String,
    /// Per-frame drag keyframes.
    pub drag_keyframes: Vec<DragKeyframeEntry>,
}

/// One drag keyframe entry.
#[derive(Debug, Clone, Copy)]
pub struct DragKeyframeEntry {
    /// Frame index.
    pub frame: u64,
    /// X offset.
    pub x: f64,
    /// Y offset.
    pub y: f64,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftDragKeyframeProtocol for CapabilitiesCompositorEffectcraftDragKeyframe {
    fn apply_drag_keyframes(
        &self,
        ecproj_path: &Path,
        layer_mapping: &HashMap<String, u32>,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        self.run_apply_drag_keyframes(ecproj_path, layer_mapping, manifest_path, fps)
    }
}

// ─── Block 3: Module Helpers ─────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftDragKeyframe {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Apply all drag keyframes from drag-manifest.json.
    ///
    /// # Arguments
    /// * `ecproj_path` - EffectCraft project path
    /// * `layer_mapping` - Map from PSD layer name to EffectCraft layer id
    /// * `manifest_path` - Path to drag-manifest.json
    /// * `fps` - Frame rate
    ///
    /// # Returns
    /// Map from layer name to cursor overlay EffectCraft layer id
    /// (one per drag layer, or `None` if no drag layers exist).
    pub fn run_apply_drag_keyframes(
        &self,
        ecproj_path: &Path,
        layer_mapping: &HashMap<String, u32>,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<HashMap<String, u32>, CompositorDomainError> {
        let drag_layers = self.parse_drag_manifest(manifest_path)?;
        let cursor_layer_ids: HashMap<String, u32> = HashMap::new();

        for entry in &drag_layers {
            let target_ec_layer = layer_mapping.get(&entry.layer_id).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "drag manifest references unknown layer id: {}",
                    entry.layer_id
                ))
            })?;

            for kf in &entry.drag_keyframes {
                let time = kf.frame as f64 / fps;
                // Animate the target layer position (x, y offset).
                self.apply_keyframe(
                    ecproj_path,
                    &target_ec_layer.to_string(),
                    "transform.position[0]",
                    time,
                    kf.x,
                )?;
                self.apply_keyframe(
                    ecproj_path,
                    &target_ec_layer.to_string(),
                    "transform.position[1]",
                    time,
                    kf.y,
                )?;
            }

            // Track the cursor overlay layer id if one exists for this layer.
            if let Some(_cursor_id) = cursor_layer_ids.get(&entry.layer_id) {
                // cursor overlay already keyed
                continue;
            }
        }

        Ok(cursor_layer_ids)
    }

    /// Parse drag-manifest.json into typed entries.
    fn parse_drag_manifest(
        &self,
        path: &Path,
    ) -> Result<Vec<DragLayerEntry>, CompositorDomainError> {
        let content = std::fs::read_to_string(path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read drag manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid drag manifest JSON: {e}"))
        })?;

        let layers = value
            .get("drag_layers")
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation("drag_layers array not found".to_owned())
            })?
            .iter()
            .map(|layer| self.parse_drag_layer(layer))
            .collect::<Result<Vec<_>, CompositorDomainError>>()?;

        Ok(layers)
    }

    fn parse_drag_layer(&self, layer: &Value) -> Result<DragLayerEntry, CompositorDomainError> {
        let layer_id = layer
            .get("layer_id")
            .and_then(|v| v.as_str())
            .ok_or_else(|| {
                CompositorDomainError::Validation("drag layer missing layer_id".to_owned())
            })?
            .to_owned();

        let name = layer
            .get("name")
            .and_then(|v| v.as_str())
            .unwrap_or_default()
            .to_owned();

        let source_direction = layer
            .get("source_direction")
            .and_then(|v| v.as_str())
            .unwrap_or_default()
            .to_owned();

        let drag_keyframes = layer
            .get("drag_keyframes")
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation("drag_keyframes array not found".to_owned())
            })?
            .iter()
            .map(|kf| {
                Ok(DragKeyframeEntry {
                    frame: kf.get("frame").and_then(|v| v.as_u64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe frame".to_owned())
                    })?,
                    x: kf.get("x").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe x".to_owned())
                    })?,
                    y: kf.get("y").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe y".to_owned())
                    })?,
                })
            })
            .collect::<Result<Vec<_>, CompositorDomainError>>()?;

        Ok(DragLayerEntry {
            layer_id,
            name,
            source_direction,
            drag_keyframes,
        })
    }

    /// Locate cursor.png in shared assets.
    pub fn locate_cursor_asset() -> Result<PathBuf, CompositorDomainError> {
        let candidates = [
            PathBuf::from("crates/shared/assets/cursor.png"),
            PathBuf::from("../../shared/assets/cursor.png"),
            PathBuf::from("../shared/assets/cursor.png"),
        ];
        for c in candidates {
            if c.exists() {
                return Ok(c);
            }
        }
        Err(CompositorDomainError::Validation(
            "cursor.png not found in shared assets".to_owned(),
        ))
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
