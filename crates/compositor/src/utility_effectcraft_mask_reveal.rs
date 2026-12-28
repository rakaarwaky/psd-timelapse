//! Mask-reveal geometry helpers shared by the compositor utility and
//! capability layers.
//!
//! `sweep_runs_forward` determines whether a mask-reveal sweep runs in the
//! forward direction (top→bottom or left→right) or the reverse direction
//! (bottom→top or right→left), based on the motion keyframe span.
//! `mask_reveal_config_for_layer` / `mask_reveal_config_for_stroke` derive the
//! full [`RoundedRectRevealConfig`] (axis, capsule anchor, lag/inset ring) from
//! the scripting manifest bounds and the composition fit transform.
//!
//! This module sits in the utility layer so both the shared compositor helpers
//! and the `capabilities_compositor_mask_reveal` capability can use it without
//! creating a forbidden capability→utility import cycle (AES201/AES205).

use psd_shared::taxonomy_common_constant::{BRUSH_MATTE_CROSS_SCALE, BRUSH_RING_CROSS_SCALE};
use psd_shared::taxonomy_effectcraft_constant::BRUSH_REVEAL_NAME_PREFIX;
use serde_json::Value;

use crate::taxonomy_compositor_constant::BRUSH_REVEAL_CAP_LAG_RATIO;
use crate::taxonomy_compositor_vo::{MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis};

/// Whether the sweep runs "forward" along the sweep axis — top→bottom for
/// Vertical, left→right for Horizontal — derived from the motion keyframes'
/// first and last positions. A reverse sweep runs bottom→top / right→left.
#[must_use]
pub fn sweep_runs_forward(sweep_axis: &SweepAxis, motion_kfs: &[MotionKeyframeVO]) -> bool {
    match (motion_kfs.first(), motion_kfs.last()) {
        (Some(first), Some(last)) => match sweep_axis {
            SweepAxis::Vertical => last.y >= first.y,
            SweepAxis::Horizontal => last.x >= first.x,
        },
        _ => true,
    }
}

/// Derive a [`RoundedRectRevealConfig`] from `scripting-manifest.json` layer bounds
/// (or `motion_kfs` span fallback) and the composition `fit_transform`.
#[must_use]
pub fn mask_reveal_config_for_layer(
    layer_id: &str,
    manifest_layers: &[Value],
    motion_kfs: &[MotionKeyframeVO],
    fps: f64,
    fit_transform: (f64, f64, f64),
) -> RoundedRectRevealConfig {
    mask_reveal_config_for_stroke(
        layer_id,
        manifest_layers,
        motion_kfs,
        fps,
        fit_transform,
        None,
    )
}

pub(crate) fn mask_reveal_config_for_stroke(
    layer_id: &str,
    manifest_layers: &[Value],
    motion_kfs: &[MotionKeyframeVO],
    fps: f64,
    fit_transform: (f64, f64, f64),
    stroke: Option<psd_shared::taxonomy_common_vo::BrushStrokeVO>,
) -> RoundedRectRevealConfig {
    let fit_scale = fit_transform.0;
    let offset_y = fit_transform.2;
    let bounds = manifest_layers
        .iter()
        .find(|l| l.get("id").and_then(|v| v.as_str()) == Some(layer_id))
        .and_then(|l| l.get("bounds"));
    let offset_x = fit_transform.1;
    let (sweep_axis, cross_axis_size) = if let Some(stroke) = stroke {
        (
            stroke.axis,
            stroke.diameter_psd * fit_scale * BRUSH_MATTE_CROSS_SCALE / BRUSH_RING_CROSS_SCALE,
        )
    } else if let Some(b) = bounds {
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let axis = if w >= h {
            SweepAxis::Horizontal
        } else {
            SweepAxis::Vertical
        };
        // Keep the ring proportional even for small designs so it fits
        // within the animator's proportional clearance at both ends.
        let cross = w.min(h) * fit_scale * BRUSH_MATTE_CROSS_SCALE;
        (axis, if cross > 0.0 { cross } else { 20.0 })
    } else {
        let sweep_axis = if let (Some(first), Some(last)) = (motion_kfs.first(), motion_kfs.last())
        {
            if (last.x - first.x).abs() >= (last.y - first.y).abs() {
                SweepAxis::Horizontal
            } else {
                SweepAxis::Vertical
            }
        } else {
            SweepAxis::Horizontal
        };
        (sweep_axis, (200.0 * fit_scale).max(20.0))
    };
    let forward = sweep_runs_forward(&sweep_axis, motion_kfs);

    let mut position_y_anchor = if let Some(b) = bounds {
        let y = b.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if sweep_axis == SweepAxis::Horizontal {
            // Horizontal: capsule centered vertically on the layer.
            (y + h / 2.0) * fit_scale + offset_y
        } else if forward {
            // Vertical forward: capsule pinned to the layer's top edge.
            y * fit_scale + offset_y
        } else {
            // Vertical reverse: capsule pinned to the layer's bottom edge.
            (y + h) * fit_scale + offset_y
        }
    } else {
        0.0
    };
    let mut position_x_anchor = if let Some(b) = bounds {
        let x = b.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if sweep_axis == SweepAxis::Vertical {
            // Vertical: capsule centered horizontally on the layer.
            (x + w / 2.0) * fit_scale + offset_x
        } else if forward {
            // Horizontal forward: capsule pinned to the layer's left edge.
            x * fit_scale + offset_x
        } else {
            // Horizontal reverse: capsule pinned to the layer's right edge.
            (x + w) * fit_scale + offset_x
        }
    } else {
        0.0
    };
    if let (Some(first), Some(last)) = (motion_kfs.first(), motion_kfs.last()) {
        let (anchor, start, end, origin_key, length_key, offset) = match sweep_axis {
            SweepAxis::Horizontal => (
                &mut position_x_anchor,
                first.x,
                last.x,
                "x",
                "width",
                offset_x,
            ),
            SweepAxis::Vertical => (
                &mut position_y_anchor,
                first.y,
                last.y,
                "y",
                "height",
                offset_y,
            ),
        };
        let start = offset + start * fit_scale;
        let end = offset + end * fit_scale;
        let direction = if forward { 1.0 } else { -1.0 };
        if bounds.is_none() || direction * (start - *anchor) < 0.0 {
            *anchor = start;
        }
        if let Some(bounds) = bounds {
            let origin = bounds
                .get(origin_key)
                .and_then(Value::as_f64)
                .unwrap_or(0.0);
            let length = bounds
                .get(length_key)
                .and_then(Value::as_f64)
                .unwrap_or(0.0);
            let exit_edge = offset + (origin + if forward { length } else { 0.0 }) * fit_scale;
            // Inset the rounded cap inside the brush ring. For strokes with
            // less clearance, keep the design inside the capsule at the end.
            let end_of_straight_section = *anchor + (end - start);
            let lag = (direction * (end_of_straight_section - exit_edge))
                .clamp(0.0, cross_axis_size * BRUSH_REVEAL_CAP_LAG_RATIO);
            *anchor -= direction * lag;
        }
    }
    RoundedRectRevealConfig {
        sweep_axis,
        fps,
        shape_name: format!("{}{layer_id}", BRUSH_REVEAL_NAME_PREFIX),
        roundedness: 100,
        fit_transform,
        cross_axis_size,
        position_y_anchor,
        position_x_anchor,
    }
}
