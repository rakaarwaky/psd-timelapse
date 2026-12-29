//! Apply a brush manifest to a persistent EffectCraft session.
//!
//! Lives in the capabilities layer because it drives the session protocol
//! (`ICompositorEffectcraftSessionProtocol`): plans the brush overlay keyframe
//! ops, imports `brush.png`, and clamps keys into each layer's active range.

use std::collections::HashMap;

use psd_shared::taxonomy_common_constant::{BRUSH_MATTE_CROSS_SCALE, BRUSH_RING_CROSS_SCALE};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushApplyProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::BRUSH_ASSET_SIZE_PX;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeOp, BrushLayerManifest, EffectcraftKeyframes};
use crate::utility_effectcraft_params::{
    clamp_key_time, linear_position_keys, session_apply_scalar_keyframe,
    session_apply_vec3_keyframe,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that applies the brush manifest to a persistent session.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftBrushApply;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftBrushApplyProtocol for CapabilitiesCompositorEffectcraftBrushApply {
    fn apply_brush_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layers: &[BrushLayerManifest],
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &HashMap<String, f64>,
        layer_active_ranges: &HashMap<String, (f64, f64)>,
    ) -> Result<(), CompositorDomainError> {
        session_apply_brush_manifest(
            session,
            layers,
            fps_f64,
            fit_transform,
            cross_axes,
            layer_active_ranges,
        )
    }

    fn clamp_brush_keyframes(
        &self,
        layers: &mut [BrushLayerManifest],
        fps_f64: f64,
        layer_active_ranges: &HashMap<String, (f64, f64)>,
    ) {
        clamp_brush_keyframes(layers, fps_f64, layer_active_ranges);
    }

    fn apply_ranged_brush_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layers: &[BrushLayerManifest],
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &HashMap<String, f64>,
    ) -> Result<(), CompositorDomainError> {
        session_apply_ranged_brush_manifest(session, layers, fps_f64, fit_transform, cross_axes)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftBrushApply {
    /// Construct the capability.
    #[must_use]
    pub fn new() -> Self {
        Self
    }
}

/// Plan EffectCraft keyframe operations for the shared brush overlay layer.
///
/// Returns an empty vector when `layers` contains no motion or brush keyframes,
/// allowing callers to skip importing `brush.png`.
///
/// `cross_axes` maps each manifest layer id to its cross-axis size in
/// composition pixels (the design's perpendicular dimension × fit × 1.2).
/// Size the brush footage so its inner ring is wider than the design.
#[must_use]
pub fn plan_brush_keyframes(
    layers: &[BrushLayerManifest],
    fps: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &HashMap<String, f64>,
) -> Vec<BrushKeyframeOp> {
    let windows: Vec<(i64, i64)> = layers
        .iter()
        .filter_map(|layer| {
            let frames = layer
                .motion_keyframes
                .iter()
                .map(|mk| mk.frame)
                .chain(layer.brush_keyframes.iter().map(|bk| bk.frame));
            let min_f = frames.clone().min()?;
            let max_f = frames.max()?;
            Some((min_f, max_f))
        })
        .collect();
    if windows.is_empty() {
        return Vec::new();
    }

    let (fit_scale, offset_x, offset_y) = fit_transform;
    // Per-layer cross-axis in comp px; default to fit_scale so the brush
    // still shows something sensible when the manifest has no bounds.
    let default_cross = 200.0 * fit_scale;
    let scale_for_cross = |cross: f64| cross / BRUSH_ASSET_SIZE_PX * 100.0;
    let mut ops = Vec::new();

    // Hide brush outside stroke windows.
    for frame in EffectcraftKeyframes::brush_hide_opacity_frames(&windows) {
        ops.push(BrushKeyframeOp::Scalar {
            path: "transform/opacity",
            time_sec: frame as f64 / fps,
            value: 0.0,
        });
    }

    for layer in layers {
        // Per-layer cross-axis: prefer the design bounds, fall back to default.
        let ring_width = layer
            .brush_stroke
            .map(|stroke| stroke.diameter_psd * fit_scale)
            .or_else(|| {
                cross_axes
                    .get(&layer.layer_id)
                    .map(|cross| cross / BRUSH_MATTE_CROSS_SCALE * BRUSH_RING_CROSS_SCALE)
            })
            .unwrap_or(default_cross);
        let layer_scale = [
            scale_for_cross(ring_width),
            scale_for_cross(ring_width),
            100.0,
        ];

        // First and last frame across both motion and brush keyframes.
        let first_frame = layer
            .motion_keyframes
            .first()
            .map(|mk| mk.frame)
            .or_else(|| layer.brush_keyframes.first().map(|bk| bk.frame));
        let last_frame = layer
            .motion_keyframes
            .last()
            .map(|mk| mk.frame)
            .or_else(|| layer.brush_keyframes.last().map(|bk| bk.frame));

        // Scale keyframe at first and last frame only; scale never follows bk.size.
        if let Some(first) = first_frame {
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec: first as f64 / fps,
                value: layer_scale,
            });
        }
        if let (Some(first), Some(last)) = (first_frame, last_frame)
            && last != first
        {
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec: last as f64 / fps,
                value: layer_scale,
            });
        }

        for mk in &layer.motion_keyframes {
            let time_sec = mk.frame as f64 / fps;
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/position",
                time_sec,
                value: [
                    offset_x + mk.x * fit_scale,
                    offset_y + mk.y * fit_scale,
                    0.0,
                ],
            });
            // Opacity from mk.opacity only when no brush keyframes exist.
            if layer.brush_keyframes.is_empty() {
                ops.push(BrushKeyframeOp::Scalar {
                    path: "transform/opacity",
                    time_sec,
                    value: mk.opacity.clamp(0.0, 1.0) * 100.0,
                });
            }
        }

        for bk in &layer.brush_keyframes {
            let time_sec = bk.frame as f64 / fps;
            // Scale without bk.size modulation: same layer_scale at bk frames.
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec,
                value: layer_scale,
            });
            ops.push(BrushKeyframeOp::Scalar {
                path: "transform/opacity",
                time_sec,
                value: bk.opacity.clamp(0.0, 1.0) * 100.0,
            });
        }
    }

    ops
}

/// Apply parsed brush manifest keyframes to a persistent EffectCraft session.
///
/// `layer_active_ranges` clamps `prop.addKey` times into each layer's active
/// span. Scale-key endpoints follow input order (`first()`/`last()` of each
/// keyframe vec); the opacity hide-window follows `min()`/`max()` across both.
pub fn session_apply_brush_manifest(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    layers: &[BrushLayerManifest],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &HashMap<String, f64>,
    layer_active_ranges: &HashMap<String, (f64, f64)>,
) -> Result<(), CompositorDomainError> {
    let mut layers = layers.to_vec();
    clamp_brush_keyframes(&mut layers, fps_f64, layer_active_ranges);
    session_apply_ranged_brush_manifest(session, &layers, fps_f64, fit_transform, cross_axes)
}

/// Apply the same active frame range to the brush overlay and its matte.
pub(crate) fn clamp_brush_keyframes(
    layers: &mut [BrushLayerManifest],
    fps_f64: f64,
    layer_active_ranges: &HashMap<String, (f64, f64)>,
) {
    for layer in layers {
        if layer.motion_keyframes.is_empty() && layer.brush_keyframes.is_empty() {
            continue;
        }
        let (in_sec, out_sec) = layer_active_ranges
            .get(&layer.layer_id)
            .copied()
            .unwrap_or((0.0, f64::INFINITY));
        let layer_ref = layer.layer_id.as_str();
        let clamp_to_frame = |frame: i64| -> i64 {
            // Lossless frame round-trip for integer fps (the production case);
            // at non-integer fps the engine snaps to frame boundaries anyway.
            (clamp_key_time(frame as f64 / fps_f64, in_sec, out_sec, Some(layer_ref)) * fps_f64)
                .round() as i64
        };
        for mk in &mut layer.motion_keyframes {
            mk.frame = clamp_to_frame(mk.frame);
        }
        for bk in &mut layer.brush_keyframes {
            bk.frame = clamp_to_frame(bk.frame);
        }
    }
}

pub(crate) fn session_apply_ranged_brush_manifest(
    session: &mut dyn ICompositorEffectcraftSessionProtocol,
    layers: &[BrushLayerManifest],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &HashMap<String, f64>,
) -> Result<(), CompositorDomainError> {
    if layers.is_empty() {
        return Ok(());
    }
    let ops = plan_brush_keyframes(layers, fps_f64, fit_transform, cross_axes);
    if ops.is_empty() {
        tracing::warn!("Brush manifest has no keyframes; skipping brush overlay import");
        return Ok(());
    }
    let brush_layer_vo = session.import_brush_overlay()?;
    let brush_layer = brush_layer_vo.value;
    let mut position_times = Vec::new();
    for op in ops {
        match op {
            BrushKeyframeOp::Scalar {
                path,
                time_sec,
                value,
            } => session_apply_scalar_keyframe(session, brush_layer, path, time_sec, value)?,
            BrushKeyframeOp::Vec3 {
                path,
                time_sec,
                value,
            } => {
                session_apply_vec3_keyframe(session, brush_layer, path, time_sec, value)?;
                if path == "transform/position" {
                    position_times.push(time_sec);
                }
            }
        }
    }
    if !position_times.is_empty() {
        session.exec(
            "keys.interpolation",
            linear_position_keys(brush_layer, position_times),
        )?;
    }
    Ok(())
}
