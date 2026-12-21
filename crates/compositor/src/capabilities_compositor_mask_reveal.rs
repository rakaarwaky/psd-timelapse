//! EffectCraft mask reveal capability.
//!
//! Creates a rounded-rectangle (capsule) shape layer at the brush start
//! position and animates its size and midpoint position along the sweep axis
//! so the underlying layer is revealed progressively as the capsule grows.
//!
//! EffectCraft shape commands & property paths used:
//! - `layer.newShape` → create shape layer (`kind: rounded`, non-zero cross-axis)
//! - `prop.toggleAnimation` + `prop.addKey` on:
//!   - `contents/group/contents/rect/roundness`
//!   - `contents/group/contents/rect/size` (`[width, height]`)
//!   - `transform/position` (`[x, y, 0.0]`)
//! - `layer.setTrackMatte` → assign shape layer as `alpha` track matte

use std::path::Path;

use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    BrushKeyframeVO, MaskRevealPlan, MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
};
use crate::utility_effectcraft_runner::{parse_effectcraft_layer_id, run_effectcraft};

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
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: &RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError> {
        Self::apply_mask_reveal_with(layer, motion_kfs, brush_kfs, config, |cmd, params| {
            let params_str = params.to_string();
            run_effectcraft(ecproj_path, &["exec", cmd, "--params", &params_str])
        })
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftMaskReveal {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Apply rounded-rectangle mask reveal using an injectable EffectCraft
    /// command executor.
    pub fn apply_mask_reveal_with<F>(
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: RoundedRectRevealConfig,
        mut exec_fn: F,
    ) -> Result<u32, CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        config
            .validate()
            .map_err(CompositorDomainError::Validation)?;
        if motion_kfs.is_empty() || brush_kfs.is_empty() {
            return Err(CompositorDomainError::Validation(
                "mask reveal requires non-empty motion and brush keyframes".to_owned(),
            ));
        }

        // 1) Create the capsule shape layer at the start position.
        let start = motion_kfs[0];
        let shape_id =
            Self::create_rounded_rect_shape_with(&config, start.x, start.y, &mut exec_fn)?;

        // 2) Set the rounded rectangle corner to 100 % (capsule / stadium).
        let corner_path = "shape[0].cornerLength";
        Self::toggle_animation(shape_id, corner_path, &mut exec_fn);
        Self::add_key(
            shape_id,
            corner_path,
            0.0,
            f64::from(config.roundedness),
            &mut exec_fn,
        )?;

        // 3) Keyframe size along the sweep axis for each brush keyframe.
        let size_path = match config.sweep_axis {
            SweepAxis::Horizontal => "shape[0].size[0]",
            SweepAxis::Vertical => "shape[0].size[1]",
        };
        Self::toggle_animation(shape_id, size_path, &mut exec_fn);

        for bk in brush_kfs {
            let time = bk.frame as f64 / config.fps;
            Self::add_key(shape_id, size_path, time, bk.size, &mut exec_fn)?;
        }

        // 4) Track the brush head position along the sweep axis so the
        // capsule "leads" with the brush; the opposite axis stays at the
        // start coordinate (the capsule grows from there).
        let pos_x = "transform[0].position[0]";
        let pos_y = "transform[0].position[1]";
        Self::toggle_animation(shape_id, pos_x, &mut exec_fn);
        Self::toggle_animation(shape_id, pos_y, &mut exec_fn);

        for mk in motion_kfs {
            let time = mk.frame as f64 / config.fps;
            Self::add_key(shape_id, pos_x, time, mk.x, &mut exec_fn)?;
            Self::add_key(shape_id, pos_y, time, mk.y, &mut exec_fn)?;
        }

        // 5) Assign the shape layer as a track matte (Alpha Matte) on the
        // target layer so the capsule reveals it.
        exec_fn(
            "layer.setMatte",
            serde_json::json!({
                "layer": layer.to_json_value(),
                "matte": "alpha",
                "source": shape_id,
            }),
        )
        .map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to set alpha matte on layer {layer:?} using shape {shape_id}: {e}"
            ))
        })?;

        Ok(shape_id)
    }

    /// Create a rounded-rectangle shape layer via `layer.newShape`.
    fn create_rounded_rect_shape_with<F>(
        config: &RoundedRectRevealConfig,
        x: f64,
        y: f64,
        exec_fn: &mut F,
    ) -> Result<u32, CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        let result = exec_fn(
            "layer.newShape",
            serde_json::json!({
                "kind": "rounded",
                "name": config.shape_name,
                "size": [0, 0],
                "position": [x, y],
                "fill": [0, 0, 0],
                "fillType": "solid",
                "stroke": false,
            }),
        )?;
    }

    /// Toggle animation on a property path (best-effort; `prop.addKey` still runs).
    fn toggle_animation<F>(shape_id: u32, prop_path: &str, exec_fn: &mut F)
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        if let Err(e) = exec_fn(
            "prop.toggleAnimation",
            serde_json::json!({
                "layer": shape_id,
                "path": prop_path,
            }),
        ) {
            tracing::warn!(
                "prop.toggleAnimation failed for shape {shape_id} {prop_path} (non-fatal, continuing with prop.addKey): {e}"
            );
        }
    }

    /// Add one keyframe on a property path.
    fn add_key<F>(
        shape_id: u32,
        prop_path: &str,
        time_sec: f64,
        value: f64,
        exec_fn: &mut F,
    ) -> Result<(), CompositorDomainError>
    where
        F: FnMut(&str, serde_json::Value) -> Result<serde_json::Value, CompositorDomainError>,
    {
        exec_fn(
            "prop.addKey",
            serde_json::json!({
                "layer": shape_id,
                "path": prop_path,
                "time": time_sec,
                "value": value,
            }),
        )
        .map_err(|e| {
            CompositorDomainError::Validation(format!(
                "failed to add keyframe on shape {shape_id} {prop_path} at {time_sec}s: {e}"
            ))
        })?;
        Ok(())
    }

    Ok(MaskRevealPlan {
        initial_size,
        initial_pos,
        size_keys,
        pos_keys,
    })
}

fn parse_target_layer_value(layer_id: &str) -> Result<Value, CompositorDomainError> {
    let trimmed = layer_id.trim();
    let num = trimmed.parse::<u32>().map_err(|_| {
        CompositorDomainError::Validation(format!(
            "mask reveal target layer_id must be a numeric u32 id, got {layer_id:?}"
        ))
    })?;
    Ok(json!(num))
}
