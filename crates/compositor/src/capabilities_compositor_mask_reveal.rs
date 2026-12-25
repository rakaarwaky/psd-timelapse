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

        // 1) Create the capsule shape layer at the design's corner start point
        //    (static position) with its full static size. The reveal is driven
        //    entirely by keyframed transform/scale, so the shape never moves
        //    and the already-revealed pixels are never re-hidden.
        //
        // EffectCraft `layer.newShape` places the rounded-rect's *centre* at
        // `position` (the rect is centred on [0,0] and scaled about its own
        // anchor [0,0]), so the top-left corner of a [w, h] capsule sits at
        // `[px - w/2, py - h/2]`. Shift the centre so the capsule's corner
        // lands exactly on `plan.static_pos`. The transform anchor is pinned
        // to `static_pos` (the corner) via `transform/anchor` =
        // `[corner - center]`, so `transform/scale` grows the capsule *outward
        // from that corner* instead of from its centre: a horizontal sweep
        // grows rightward from the bottom-left corner and a vertical sweep
        // grows downward from the top-left corner. Without the anchor shift
        // the centre-pinned scale would leave a dead band on the layer's
        // top/left side of the sweep.
        let center_pos = [
            plan.static_pos[0] + plan.static_size[0] / 2.0,
            plan.static_pos[1] + plan.static_size[1] / 2.0,
        ];
        let anchor_pos = [
            plan.static_pos[0] - center_pos[0],
            plan.static_pos[1] - center_pos[1],
        ];
        let result = exec(
            "layer.newShape",
            json!({
                "kind": "rounded",
                "name": config.shape_name,
                "size": plan.static_size,
                "position": center_pos,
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
        exec(
            "layer.setTransform",
            json!({
                "layer": shape_id,
                "prop": "anchor",
                "value": [anchor_pos[0], anchor_pos[1], 0.0],
            }),
        )?;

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

        // 3) Keyframe transform/scale: the sweep axis grows 0 -> 100 across the
        //    motion envelope; the cross axis stays 100 (full thickness). No
        //    position or rect-size keyframes are emitted, so the capsule grows
        //    outward from its corner and never re-hides revealed pixels.
        let scale_path = "transform/scale";
        Self::toggle_animation(shape_id, scale_path, &mut exec);
        for (time, scale) in &plan.scale_keys {
            exec(
                "prop.addKey",
                json!({
                    "layer": shape_id,
                    "path": scale_path,
                    "time": *time,
                    "value": [scale[0], scale[1], scale[2]],
                }),
            )?;
        }

        // 4) Assign the shape layer as an Alpha Track Matte on the target layer.
        exec(
            "layer.setTrackMatte",
            json!({
                "layer": layer.to_json_value(),
                "matte": shape_id,
                "kind": "alpha",
            }),
        )?;

        // 5) Enable threeD + motionBlur switches on the shape layer so it follows
        //    the camera perspective correctly. Without this, the capsule stays in
        //    2D space while the camera moves in 3D, breaking the spotlight.
        //    The switch lists and exec logic live in the single shared
        //    `utility_effectcraft_three_d_camera` and
        //    `utility_effectcraft_motion_blur` modules.
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            shape_id, &mut exec,
        )?;
        crate::utility_effectcraft_motion_blur::enable_motion_blur_switches(shape_id, &mut exec)?;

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
    let cross_default = config.cross_axis_size;

    // Global sweep envelope along the sweep axis, in composition space.
    let mut min_x = f64::INFINITY;
    let mut max_x = f64::NEG_INFINITY;
    let mut min_y = f64::INFINITY;
    let mut max_y = f64::NEG_INFINITY;
    for mk in motion_kfs {
        let tx = offset_x + mk.x * fit_scale;
        let ty = offset_y + mk.y * fit_scale;
        min_x = min_x.min(tx);
        max_x = max_x.max(tx);
        min_y = min_y.min(ty);
        max_y = max_y.max(ty);
    }

    // Corner start point: the design's corner in composition space from which
    // the reveal grows. The reference corner is pinned to the design's
    // comp-space corner given by `position_x_anchor` (the layer's comp-space
    // left edge) and `position_y_anchor` (the layer's comp-space bottom edge
    // for a horizontal sweep, top edge for a vertical sweep), so the capsule
    // starts exactly at the design's corner and grows outward via keyframed
    // `transform/scale` — never re-hiding revealed pixels. The motion-keyframe
    // envelope (min_x/max_x/min_y/max_y) is still used to size the capsule and
    // drive the per-keyframe scale progress below, but no longer anchors the
    // capsule's spawn corner.
    let static_pos = match config.sweep_axis {
        SweepAxis::Horizontal => [config.position_x_anchor, config.position_y_anchor],
        SweepAxis::Vertical => [config.position_x_anchor, config.position_y_anchor],
    };
    let static_size = match config.sweep_axis {
        SweepAxis::Horizontal => [max_x - min_x, cross_default],
        SweepAxis::Vertical => [cross_default, max_y - min_y],
    };

    // Per-keyframe running envelope -> sweep-axis scale percentage (0..=100).
    // The cross-axis scale is a constant 100 (the capsule keeps its full
    // thickness); only the sweep axis is keyframed.
    let mut scale_keys = Vec::with_capacity(motion_kfs.len());
    let mut env_max_x = min_x;
    let mut env_max_y = min_y;

    for mk in motion_kfs {
        let time = mk.frame as f64 / config.fps;
        let tx = offset_x + mk.x * fit_scale;
        let ty = offset_y + mk.y * fit_scale;

        env_max_x = env_max_x.max(tx);
        env_max_y = env_max_y.max(ty);

        let scale = match config.sweep_axis {
            SweepAxis::Horizontal => {
                let extent = max_x - min_x;
                let progress = if extent > 0.0 {
                    ((env_max_x - min_x) / extent).clamp(0.0, 1.0)
                } else {
                    0.0
                };
                [progress * 100.0, 100.0, 100.0]
            }
            SweepAxis::Vertical => {
                let extent = max_y - min_y;
                let progress = if extent > 0.0 {
                    ((env_max_y - min_y) / extent).clamp(0.0, 1.0)
                } else {
                    0.0
                };
                [100.0, progress * 100.0, 100.0]
            }
        };
        scale_keys.push((time, scale));
    }

    let _ = (brush_kfs, cross_default);
    Ok(MaskRevealPlan {
        static_pos,
        static_size,
        scale_keys,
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
