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
//! - `effect.apply` (`ec.blur.gaussian`) + `prop.set` (`blurriness = 40`)
//!   → soften the alpha track-matte edge at the reveal boundary
//! - `layer.setTrackMatte` → assign shape layer as `alpha` track matte

use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    BrushKeyframeVO, LayerTarget, MaskRevealPlan, MotionKeyframeVO, RoundedRectRevealConfig,
    SweepAxis,
};
use crate::utility_effectcraft_runner::parse_effectcraft_layer_id;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that applies a rounded-rectangle (capsule) mask reveal to an
/// EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftMaskReveal;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftMaskRevealProtocol for CapabilitiesCompositorEffectcraftMaskReveal {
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

// `sweep_runs_forward` now lives in `utility_effectcraft_mask_reveal` so both
// the utility layer and this capability can use it without a forbidden
// capability→utility import cycle (AES201/AES205).
pub(crate) use crate::utility_effectcraft_mask_reveal::sweep_runs_forward;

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

        // Keep the trailing edge fixed while the rectangle grows. Animating
        // its size (rather than transform scale) preserves circular end caps.
        let forward = sweep_runs_forward(&config.sweep_axis, motion_kfs);
        let result = exec(
            "layer.newShape",
            json!({
                "kind": "rounded",
                "name": config.shape_name,
                "size": plan.static_size,
                "position": plan.static_pos,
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
        // EffectCraft takes a pixel radius. Scale the configured percentage
        // by half the capsule width so large masks also keep semicircular ends.
        let roundness_path = "contents/group/contents/rect/roundness";
        let corner_radius = config.cross_axis_size / 2.0 * f64::from(config.roundedness) / 100.0;
        Self::toggle_animation(shape_id, roundness_path, &mut exec);
        exec(
            "prop.addKey",
            json!({
                "layer": shape_id,
                "path": roundness_path,
                "time": 0.0,
                "value": corner_radius,
            }),
        )?;

        // Grow a full-width matte from the configured anchor. The anchor
        // determines where its leading edge sits relative to the brush.
        let size_path = "contents/group/contents/rect/size";
        let position_path = "transform/position";
        Self::toggle_animation(shape_id, size_path, &mut exec);
        Self::toggle_animation(shape_id, position_path, &mut exec);
        let horizontal = matches!(config.sweep_axis, SweepAxis::Horizontal);
        let cross = config.cross_axis_size;
        let full = if horizontal {
            plan.static_size[0]
        } else {
            plan.static_size[1]
        };
        let sign = if forward { 1.0 } else { -1.0 };
        for (time, scale) in &plan.scale_keys {
            let progress = if horizontal { scale[0] } else { scale[1] }.abs() / 100.0;
            let length = cross + (full - cross) * progress;
            let (size, position) = if horizontal {
                (
                    [length, cross],
                    [
                        plan.static_pos[0] + sign * length / 2.0,
                        plan.static_pos[1],
                        0.0,
                    ],
                )
            } else {
                (
                    [cross, length],
                    [
                        plan.static_pos[0],
                        plan.static_pos[1] + sign * length / 2.0,
                        0.0,
                    ],
                )
            };
            exec(
                "prop.addKey",
                json!({"layer": shape_id, "path": size_path, "time": time, "value": size}),
            )?;
            exec(
                "prop.addKey",
                json!({"layer": shape_id, "path": position_path, "time": time, "value": position}),
            )?;
        }

        exec(
            "keys.interpolation",
            crate::utility_effectcraft_params::linear_position_keys(
                shape_id,
                plan.scale_keys.iter().map(|(time, _)| *time),
            ),
        )?;

        // 3) Apply Gaussian Blur (blurriness = 40) to the shape layer so the
        //    alpha track-matte edge transitions smoothly at the reveal boundary.
        //    The effect.apply response carries a `paths` array; paths[0] is the
        //    effect's property path that prop.set will target.
        let blur_response = exec(
            "effect.apply",
            json!({"layers": [shape_id], "effect": "ec.blur.gaussian"}),
        )?;
        let blur_path = extract_effect_blur_path(&blur_response)?;
        exec(
            "prop.set",
            json!({
                "layer": shape_id,
                "path": format!("{blur_path}/blurriness"),
                "value": 40.0,
            }),
        )?;

        // 4) Assign the shape layer as an Alpha Track Matte on the target layer.
        exec(
            "layer.setTrackMatte",
            json!({
                "layer": layer.to_json_value(),
                "matte": shape_id,
                "kind": "alpha",
            }),
        )?;

        // 5) Enable threeD and disable motionBlur switches on the shape layer so it follows
        //    the camera perspective correctly. Without this, the capsule stays in
        //    2D space while the camera moves in 3D, breaking the spotlight.
        //    The switch lists and exec logic live in the single shared
        //    `utility_effectcraft_three_d_camera` and
        //    `utility_effectcraft_motion_blur` modules.
        crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches(
            shape_id, &mut exec,
        )?;
        crate::utility_effectcraft_motion_blur::disable_motion_blur_switches(shape_id, &mut exec)?;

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
/// Sweep extent is derived from the motion envelope and fit transform.
/// The public plan retains scale percentages as progress values; the command
/// builder turns them into animated rectangle sizes and positions. Brush
/// keyframes do not alter the configured cross-axis width.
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

    // Extend the sweep by half the cross-axis width on each side. The
    // content then lies within the straight section of the rounded shape.
    let forward = sweep_runs_forward(&config.sweep_axis, motion_kfs);
    let padding = cross_default / 2.0;
    let static_pos = match config.sweep_axis {
        SweepAxis::Horizontal => [
            config.position_x_anchor + if forward { -padding } else { padding },
            config.position_y_anchor,
        ],
        SweepAxis::Vertical => [
            config.position_x_anchor,
            config.position_y_anchor + if forward { -padding } else { padding },
        ],
    };
    let static_size = match config.sweep_axis {
        SweepAxis::Horizontal => [max_x - min_x + cross_default, cross_default],
        SweepAxis::Vertical => [cross_default, max_y - min_y + cross_default],
    };

    // Per-keyframe running envelope -> sweep-axis scale percentage (0..=100).
    // The cross-axis scale is a constant 100 (the capsule keeps its full
    // thickness); only the sweep axis is keyframed.
    //
    // Direction of the sweep-axis scale values follows the user's directional
    // rules:
    //   - Vertical forward  (top→bottom):   scale_y decreases 0→-100.
    //   - Vertical reverse  (bottom→top):   scale_y increases 0→100.
    //   - Horizontal forward (left→right):  scale_x increases 0→100.
    //   - Horizontal reverse (right→left):  scale_x decreases 0→-100.
    let mut scale_keys = Vec::with_capacity(motion_kfs.len());
    let mut env_max_x = min_x;
    let mut env_min_x = max_x;
    let mut env_max_y = min_y;
    let mut env_min_y = max_y;

    for mk in motion_kfs {
        let time = mk.frame as f64 / config.fps;
        let tx = offset_x + mk.x * fit_scale;
        let ty = offset_y + mk.y * fit_scale;

        env_max_x = env_max_x.max(tx);
        env_min_x = env_min_x.min(tx);
        env_max_y = env_max_y.max(ty);
        env_min_y = env_min_y.min(ty);

        let scale = match config.sweep_axis {
            SweepAxis::Horizontal => {
                let extent = max_x - min_x;
                let progress = if extent > 0.0 {
                    if forward {
                        // Left→right: scale.x keyframes go from 0 to +100.
                        (((env_max_x - min_x) / extent).clamp(0.0, 1.0)) * 100.0
                    } else {
                        // Right→left: scale.x keyframes go from 0 to -100.
                        -(((max_x - env_min_x) / extent).clamp(0.0, 1.0)) * 100.0
                    }
                } else {
                    0.0
                };
                [progress, 100.0, 100.0]
            }
            SweepAxis::Vertical => {
                let extent = max_y - min_y;
                let progress = if extent > 0.0 {
                    if forward {
                        // Top→bottom: scale.y keyframes go from 0 to -100.
                        // At the start (front not yet advanced) scale.y = 0;
                        // at the end (front fully advanced) scale.y = -100.
                        -(((env_max_y - min_y) / extent).clamp(0.0, 1.0)) * 100.0
                    } else {
                        // Bottom→top: scale.y keyframes go from 0 to +100.
                        (((max_y - env_min_y) / extent).clamp(0.0, 1.0)) * 100.0
                    }
                } else {
                    0.0
                };
                [100.0, progress, 100.0]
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

/// Extract the first usable property path from an `effect.apply` response.
///
/// A missing `paths` array, an empty `paths` array, a non-string
/// `paths[0]`, or an empty path is a validation error naming the
/// offending condition.
fn extract_effect_blur_path(response: &Value) -> Result<&str, CompositorDomainError> {
    let paths = response
        .get("paths")
        .and_then(Value::as_array)
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft effect.apply response is missing the `paths` array".to_owned(),
            )
        })?;
    let Some(first) = paths.first() else {
        return Err(CompositorDomainError::Validation(
            "EffectCraft effect.apply response has an empty `paths` array".to_owned(),
        ));
    };
    let Some(path) = first.as_str() else {
        return Err(CompositorDomainError::Validation(
            "EffectCraft effect.apply `paths[0]` is not a string".to_owned(),
        ));
    };
    let path = path.trim().trim_end_matches('/');
    if path.is_empty() {
        return Err(CompositorDomainError::Validation(
            "EffectCraft effect.apply `paths[0]` is an empty property path".to_owned(),
        ));
    }
    Ok(path)
}

fn parse_target_layer_id(layer_id: &str) -> Result<u32, CompositorDomainError> {
    let trimmed = layer_id.trim();
    trimmed.parse::<u32>().map_err(|_| {
        CompositorDomainError::Validation(format!(
            "mask reveal target layer_id must be a numeric u32 id, got {layer_id:?}"
        ))
    })
}
