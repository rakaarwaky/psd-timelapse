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
    BrushKeyframeVO, LayerTarget, MaskRevealPlan, MotionKeyframeVO, RoundedRectRevealConfig,
    SweepAxis,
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
        layer: LayerTarget<'_>,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: &RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError> {
        Self::apply_mask_reveal_with(layer, motion_kfs, brush_kfs, config, |cmd, params| {
            let params_str = params.to_string();
            run_effectcraft(ecproj_path, &["exec", cmd, "--params", &params_str])
        })
    }

    fn apply_mask_reveal_session(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layer_id: &str,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: &RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError> {
        let numeric_id = parse_target_layer_id(layer_id)?;
        Self::apply_mask_reveal_with(
            LayerTarget::Id(u64::from(numeric_id)),
            motion_kfs,
            brush_kfs,
            config,
            |cmd, params| session.exec(cmd, params),
        )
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
        layer: LayerTarget<'_>,
        motion_kfs: &[MotionKeyframeVO],
        brush_kfs: &[BrushKeyframeVO],
        config: &RoundedRectRevealConfig,
        mut exec: F,
    ) -> Result<u32, CompositorDomainError>
    where
        F: FnMut(&str, Value) -> Result<Value, CompositorDomainError>,
    {
        let plan = build_mask_reveal_plan(motion_kfs, brush_kfs, config)?;

        // 1) Create the capsule shape layer at the transformed start position
        //    with non-zero cross-axis thickness.
        let result = exec(
            "layer.newShape",
            json!({
                "kind": "rounded",
                "name": config.shape_name,
                "size": plan.initial_size,
                "position": plan.initial_pos,
                "fill": [255, 255, 255],
                "fillType": "solid",
                "stroke": false,
            }),
        )?;
        let shape_id = parse_effectcraft_layer_id(&result).ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft layer.newShape returned no layer id".to_owned(),
            )
        })?;

        // 1b) Enable 3D + motion-blur switches on the capsule shape layer so
        //     it lives in 3D space and follows the composition's 3D camera,
        //     exactly like the imported footage layers. Without this the
        //     reveal capsule is a flat 2D layer pinned to the composition
        //     plane and ignores the camera pan/zoom — the brush reveal
        //     would stay put while the camera moves.
        for switch in ["threeD", "motionBlur"] {
            exec(
                "layer.setSwitch",
                json!({
                    "layer": shape_id,
                    "switch": switch,
                    "value": true,
                }),
            )?;
        }

        // 2) Set the rounded rectangle corner radius (capsule / stadium).
        let roundness_path = "contents/group/contents/rect/roundness";
        Self::toggle_animation(shape_id, roundness_path, &mut exec);
        exec(
            "prop.addKey",
            json!({
                "layer": shape_id,
                "path": roundness_path,
                "time": 0.0,
                "value": f64::from(config.roundedness),
            }),
        )?;

        // 3) Keyframe size [width, height] with non-zero cross-axis thickness.
        let size_path = "contents/group/contents/rect/size";
        Self::toggle_animation(shape_id, size_path, &mut exec);
        for (time, size) in &plan.size_keys {
            exec(
                "prop.addKey",
                json!({
                    "layer": shape_id,
                    "path": size_path,
                    "time": *time,
                    "value": [size[0], size[1]],
                }),
            )?;
        }

        // 4) Keyframe transform/position at the midpoint of the running sweep
        //    envelope so the capsule spans [min .. max] without re-hiding pixels.
        let pos_path = "transform/position";
        Self::toggle_animation(shape_id, pos_path, &mut exec);
        for (time, pos) in &plan.pos_keys {
            exec(
                "prop.addKey",
                json!({
                    "layer": shape_id,
                    "path": pos_path,
                    "time": *time,
                    "value": [pos[0], pos[1], pos[2]],
                }),
            )?;
        }

        // 5) Assign the shape layer as an Alpha Track Matte on the target layer.
        exec(
            "layer.setTrackMatte",
            json!({
                "layer": layer.to_json_value(),
                "matte": shape_id,
                "kind": "alpha",
            }),
        )?;

        Ok(shape_id)
    }

    /// Toggle animation on a property path (best-effort; `prop.addKey` still runs).
    fn toggle_animation<F>(shape_id: u32, prop_path: &str, exec_fn: &mut F)
    where
        F: FnMut(&str, Value) -> Result<Value, CompositorDomainError>,
    {
        if let Err(e) = exec_fn(
            "prop.toggleAnimation",
            json!({
                "layer": shape_id,
                "path": prop_path,
            }),
        ) {
            tracing::warn!(
                "prop.toggleAnimation failed for shape {shape_id} {prop_path} (non-fatal, continuing with prop.addKey): {e}"
            );
        }
    }
}

/// Build the composition-space mask reveal keyframe plan from motion keyframes
/// and optional brush keyframes.
///
/// Sweep extent and midpoint position are derived uniformly from `motion_kfs`
/// using a monotonic `[min, max]` envelope along `config.sweep_axis`, scaled by
/// `config.fit_transform`. When `brush_kfs` is non-empty, `bk.size * fit_scale`
/// (falling back to `config.cross_axis_size` when `<= 0.0`) modulates the
/// cross-axis thickness per keyframe; when `brush_kfs` is empty,
/// `config.cross_axis_size` is used.
///
/// # Errors
/// Returns [`CompositorDomainError::Validation`] when `config` is invalid or
/// `motion_kfs` is empty.
pub fn build_mask_reveal_plan(
    motion_kfs: &[MotionKeyframeVO],
    brush_kfs: &[BrushKeyframeVO],
    config: &RoundedRectRevealConfig,
) -> Result<MaskRevealPlan, CompositorDomainError> {
    config
        .validate()
        .map_err(CompositorDomainError::Validation)?;
    if motion_kfs.is_empty() {
        return Err(CompositorDomainError::Validation(
            "mask reveal requires non-empty motion keyframes".to_owned(),
        ));
    }

    let (fit_scale, offset_x, offset_y) = config.fit_transform;
    let start = motion_kfs[0];
    let start_x = offset_x + start.x * fit_scale;
    let start_y = offset_y + start.y * fit_scale;
    let cross_default = config.cross_axis_size;

    let initial_size = match config.sweep_axis {
        SweepAxis::Horizontal => [0.0, cross_default],
        SweepAxis::Vertical => [cross_default, 0.0],
    };
    let initial_pos = match config.sweep_axis {
        SweepAxis::Horizontal => [start_x, config.position_y_anchor],
        SweepAxis::Vertical => [start_x, start_y],
    };

    let mut min_x = start_x;
    let mut max_x = start_x;
    let mut min_y = start_y;
    let mut max_y = start_y;

    let mut size_keys = Vec::with_capacity(motion_kfs.len());
    let mut pos_keys = Vec::with_capacity(motion_kfs.len());

    for (idx, mk) in motion_kfs.iter().enumerate() {
        let time = mk.frame as f64 / config.fps;
        let tx = offset_x + mk.x * fit_scale;
        let ty = offset_y + mk.y * fit_scale;

        min_x = min_x.min(tx);
        max_x = max_x.max(tx);
        min_y = min_y.min(ty);
        max_y = max_y.max(ty);

        let cross = match brush_kfs.get(idx) {
            Some(bk) if bk.size * fit_scale > 0.0 => {
                // Brush-driven cross thickness: bk.size (PSD stroke, ≈ 10–22)
                // expressed in comp-space px, proportional to design size.
                // The ring's on-screen width ≈ bk.size/10 * cross_default, so
                // the capsule matches the on-screen brush ring.
                cross_default * (bk.size / 10.0)
            }
            _ => cross_default,
        };

        let (size, pos) = match config.sweep_axis {
            SweepAxis::Horizontal => (
                [max_x - min_x, cross],
                [(min_x + max_x) * 0.5, config.position_y_anchor, 0.0],
            ),
            SweepAxis::Vertical => (
                [cross, max_y - min_y],
                [(start_x + tx) * 0.5, (min_y + max_y) * 0.5, 0.0],
            ),
        };
        size_keys.push((time, size));
        pos_keys.push((time, pos));
    }

    Ok(MaskRevealPlan {
        initial_size,
        initial_pos,
        size_keys,
        pos_keys,
    })
}

fn parse_target_layer_id(layer_id: &str) -> Result<u32, CompositorDomainError> {
    let trimmed = layer_id.trim();
    trimmed.parse::<u32>().map_err(|_| {
        CompositorDomainError::Validation(format!(
            "mask reveal target layer_id must be a numeric u32 id, got {layer_id:?}"
        ))
    })
}
