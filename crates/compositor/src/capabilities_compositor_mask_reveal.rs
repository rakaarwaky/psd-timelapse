//! EffectCraft mask reveal capability.
//!
//! Creates a rounded-rectangle (capsule) shape layer at the brush start
//! position and animates its size along the sweep axis so the underlying
//! layer is revealed as the capsule grows. The capsule stays open at every
//! already-swept point because the shape grows from its start edge.
//!
//! EffectCraft shape properties used:
//! - `layer.newShape` → create shape layer (`kind: rounded`, `roundedness: 100`)
//! - `prop.toggleAnimation` + `prop.addKey` → keyframe `size` (width or height)

use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftMaskRevealProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    BrushKeyframeVO, MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that applies a rounded-rectangle (capsule) mask reveal to an
/// EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftMaskReveal;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftMaskRevealProtocol for CapabilitiesCompositorEffectcraftMaskReveal {
    fn apply_mask_reveal(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError> {
        config.validate().map_err(CompositorDomainError::Validation)?;
        if motion_kfs.is_empty() || brush_kfs.is_empty() {
            return Err(CompositorDomainError::Validation(
                "mask reveal requires non-empty motion and brush keyframes".to_owned(),
            ));
        }

        // 1) Create the capsule shape layer at the start position.
        let start = motion_kfs[0];
        let shape_id = self.create_rounded_rect_shape(ecproj_path, &config, start.x, start.y)?;

        // 2) Set the rounded rectangle corner to 100 % (capsule / stadium).
        let corner_path = "shape[0].cornerLength";
        let _ = self.toggle_animation(ecproj_path, &shape_id.to_string(), corner_path);
        let _ = self.add_key(
            ecproj_path,
            &shape_id.to_string(),
            corner_path,
            0.0,
            f64::from(config.roundedness),
        );

        // 3) Keyframe size along the sweep axis for each brush keyframe.
        let size_path = match config.sweep_axis {
            SweepAxis::Horizontal => "shape[0].size[0]",
            SweepAxis::Vertical => "shape[0].size[1]",
        };
        let _ = self.toggle_animation(ecproj_path, &shape_id.to_string(), size_path);

        for bk in brush_kfs {
            let time = bk.frame as f64 / config.fps;
            let _ = self.add_key(
                ecproj_path,
                &shape_id.to_string(),
                size_path,
                time,
                bk.size,
            );
        }

        // 4) Track the brush head position along the sweep axis so the
        // capsule "leads" with the brush; the opposite axis stays at the
        // start coordinate (the capsule grows from there).
        let pos_x = "transform[0].position[0]";
        let pos_y = "transform[0].position[1]";
        let _ = self.toggle_animation(ecproj_path, &shape_id.to_string(), pos_x);
        let _ = self.toggle_animation(ecproj_path, &shape_id.to_string(), pos_y);

        for mk in motion_kfs {
            let time = mk.frame as f64 / config.fps;
            let _ = self.add_key(
                ecproj_path,
                &shape_id.to_string(),
                pos_x,
                time,
                mk.x,
            );
            let _ = self.add_key(
                ecproj_path,
                &shape_id.to_string(),
                pos_y,
                time,
                mk.y,
            );
        }

        // 5) Assign the shape layer as a track matte (Alpha Matte) on the
        // target layer so the capsule reveals it.
        let matte_param = format!(
            "{{\"layer\": {layer_id}, \"matte\": \"alpha\", \"source\": {shape_id}}}"
        );
        let _ = self.run_effectcraft(ecproj_path, &["exec", "layer.setMatte", "--params", &matte_param]);

        Ok(shape_id)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftMaskReveal {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Create a rounded-rectangle shape layer via `layer.newShape`.
    fn create_rounded_rect_shape(
        &self,
        ecproj_path: &Path,
        config: &RoundedRectRevealConfig,
        x: f64,
        y: f64,
    ) -> Result<u32, CompositorDomainError> {
        let params = format!(
            r#"{{"kind": "rounded", "name": "{name}", "size": [0, 0], "position": [{x}, {y}], "fill": [0, 0, 0], "fillType": "solid", "stroke": false}}"#,
            name = config.shape_name
        );
        let result = self.run_effectcraft(
            ecproj_path,
            &["exec", "layer.newShape", "--params", &params],
        )?;
        result
            .get("layer")
            .and_then(|v| v.as_u64())
            .map(|id| id as u32)
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft layer.newShape returned no layer id".to_owned(),
                )
            })
    }

    /// Toggle animation on a property path.
    fn toggle_animation(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            r#"{{"layer": {layer_id}, "path": "{prop_path}"}}"#
        );
        self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        )?;
        Ok(())
    }

    /// Add one keyframe on a property path.
    fn add_key(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            r#"{{"layer": {layer_id}, "path": "{prop_path}", "time": {time_sec}, "value": {value}}}"#
        );
        self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.addKey", "--params", &params],
        )?;
        Ok(())
    }

    /// Spawn `effectcraft-cli` and parse its JSON stdout.
    fn run_effectcraft(
        &self,
        ecproj_path: &Path,
        args: &[&str],
    ) -> Result<serde_json::Value, CompositorDomainError> {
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
            return Ok(serde_json::Value::Null);
        }
        serde_json::from_str(trimmed).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
            ))
        })
    }
}
