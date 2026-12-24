//! EffectCraft brush-manifest helpers.
//!
//! Parses `brush-manifest.json`, plans keyframe operations for the shared
//! brush overlay layer, computes brush-hide opacity frames, derives mask
//! reveal configs, and applies brush keyframes to a persistent EffectCraft
//! session.

use std::path::Path;

use crate::taxonomy_compositor_constant::BRUSH_ASSET_SIZE_PX;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    BrushKeyframeOp, BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO,
};
use serde_json::Value;

/// Parse `brush-manifest.json` into typed layer entries.
pub fn parse_brush_manifest(
    path: &Path,
) -> Result<Vec<crate::taxonomy_compositor_vo::BrushLayerManifest>, CompositorDomainError> {
    let content = std::fs::read_to_string(path).map_err(|e| {
        CompositorDomainError::Validation(format!("Failed to read brush manifest: {e}"))
    })?;
    let value: Value = serde_json::from_str(&content).map_err(|e| {
        CompositorDomainError::Validation(format!("Invalid brush manifest JSON: {e}"))
    })?;
    parse_brush_manifest_value(&value)
}

/// Parse `brush-manifest.json` `Value` into typed layer entries.
pub fn parse_brush_manifest_value(
    value: &Value,
) -> Result<Vec<BrushLayerManifest>, CompositorDomainError> {
    let layers = value
        .get("brush_layers")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation("brush_layers array not found".to_owned())
        })?;
    let mut parsed = Vec::with_capacity(layers.len());
    for layer in layers {
        let layer_id = layer
            .get("layer_id")
            .and_then(|v| v.as_str())
            .unwrap_or_default()
            .to_owned();
        let motion_arr = layer.get("motion_keyframes").and_then(|v| v.as_array());
        let brush_arr = layer.get("brush_keyframes").and_then(|v| v.as_array());
        if motion_arr.is_none() && brush_arr.is_none() {
            tracing::warn!(
                "Skipping brush_layers layer {layer_id}: neither motion_keyframes nor brush_keyframes is an array"
            );
            continue;
        }
        let motion_kfs = motion_arr
            .map(|arr| {
                arr.iter()
                    .enumerate()
                    .filter_map(|(kf_idx, kf)| {
                        let (Some(frame), Some(x), Some(y)) = (
                            kf.get("frame").and_then(|v| v.as_i64()),
                            kf.get("x").and_then(|v| v.as_f64()),
                            kf.get("y").and_then(|v| v.as_f64()),
                        ) else {
                            tracing::warn!(
                                "Skipping layer {layer_id} motion_keyframes[{kf_idx}]: missing or invalid frame/x/y"
                            );
                            return None;
                        };
                        let opacity = parse_unit_opacity(
                            kf,
                            &format!("layer {layer_id} motion_keyframes[{kf_idx}]"),
                        );
                        Some(MotionKeyframeVO::new(frame, x, y, opacity))
                    })
                    .collect()
            })
            .unwrap_or_default();
        let brush_kfs = brush_arr
            .map(|arr| {
                arr.iter()
                    .enumerate()
                    .filter_map(|(kf_idx, kf)| {
                        let Some(frame) = kf.get("frame").and_then(|v| v.as_i64()) else {
                            tracing::warn!(
                                "Skipping layer {layer_id} brush_keyframes[{kf_idx}]: missing or invalid frame"
                            );
                            return None;
                        };
                        let opacity = parse_unit_opacity(
                            kf,
                            &format!("layer {layer_id} brush_keyframes[{kf_idx}]"),
                        );
                        Some(BrushKeyframeVO::new(
                            frame,
                            kf.get("pressure").and_then(|v| v.as_f64()).unwrap_or(1.0),
                            kf.get("size").and_then(|v| v.as_f64()).unwrap_or(100.0),
                            opacity,
                        ))
                    })
                    .collect()
            })
            .unwrap_or_default();
        parsed.push(BrushLayerManifest {
            layer_id,
            motion_keyframes: motion_kfs,
            brush_keyframes: brush_kfs,
        });
    }
    Ok(parsed)
}

/// Compute non-negative frame indices where `brush.png` must be hidden
/// (`transform/opacity = 0.0`) outside active brush stroke windows.
///
/// Emits frame `0` (if the first window starts after frame `1`), `start - 1`
/// before each window when `start > 0`, and `end + 1` after each window,
/// deduplicating shared 1-frame gap boundaries.
#[must_use]
pub fn brush_hide_opacity_frames(windows: &[(i64, i64)]) -> Vec<i64> {
    let merged = crate::utility_effectcraft_drag::merge_active_frame_windows(windows);
    let mut frames = Vec::new();
    for (idx, &(start, end)) in merged.iter().enumerate() {
        if idx == 0 && start > 1 {
            frames.push(0);
        }
        if start > 0 {
            let pre = start - 1;
            if frames.last().copied() != Some(pre) {
                frames.push(pre);
            }
        }
        frames.push(end.saturating_add(1));
    }
    frames
}

fn parse_unit_opacity(kf: &Value, context: &str) -> f64 {
    match kf.get("opacity") {
        None | Some(Value::Null) => 1.0,
        Some(v) => {
            let Some(val) = v.as_f64() else {
                tracing::warn!("Non-numeric opacity in {context}; defaulting to 1.0");
                return 1.0;
            };
            if !(0.0..=1.0).contains(&val) {
                tracing::warn!(
                    "Out-of-range opacity {val} in {context} (expected 0.0..=1.0); clamping"
                );
                return val.clamp(0.0, 1.0);
            }
            val
        }
    }
}

/// Derive a [`RoundedRectRevealConfig`] from `scripting-manifest.json` layer bounds
/// (or `motion_kfs` span fallback) and the composition `fit_transform`.
#[must_use]
pub fn mask_reveal_config_for_layer(
    layer_id: &str,
    manifest_layers: &[Value],
    motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
    fps: f64,
    fit_transform: (f64, f64, f64),
) -> crate::taxonomy_compositor_vo::RoundedRectRevealConfig {
    use crate::taxonomy_compositor_vo::{RoundedRectRevealConfig, SweepAxis};

    let fit_scale = fit_transform.0;
    let offset_y = fit_transform.2;
    let bounds = manifest_layers
        .iter()
        .find(|l| l.get("id").and_then(|v| v.as_str()) == Some(layer_id))
        .and_then(|l| l.get("bounds"));
    let (sweep_axis, cross_axis_size) = if let Some(b) = bounds {
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if w >= h {
            (SweepAxis::Horizontal, (h * fit_scale * 1.2).max(20.0))
        } else {
            (SweepAxis::Vertical, (w * fit_scale * 1.2).max(20.0))
        }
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
    let position_y_anchor = if let Some(b) = bounds {
        let y = b.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if sweep_axis == SweepAxis::Horizontal {
            // For Horizontal sweep, anchor at layer bottom so capsule extends upward
            (y + h) * fit_scale + offset_y
        } else {
            // For Vertical sweep, anchor at layer top so capsule extends downward
            y * fit_scale + offset_y
        }
    } else {
        0.0
    };
    RoundedRectRevealConfig {
        sweep_axis,
        fps,
        shape_name: format!("BrushReveal_{layer_id}"),
        roundedness: 100,
        fit_transform,
        cross_axis_size,
        position_y_anchor,
    }
}

/// Plan EffectCraft keyframe operations for the shared brush overlay layer.
///
/// Returns an empty vector when `layers` contains no motion or brush keyframes,
/// allowing callers to skip importing `brush.png`.
///
/// `cross_axes` maps each manifest layer id to its cross-axis size in
/// composition pixels (the design's perpendicular dimension × fit × 1.2).
/// The brush ring scale is `cross_axis / BRUSH_ASSET_SIZE_PX * 100`, so the
/// brush grows with the design instead of being fixed.
#[must_use]
pub fn plan_brush_keyframes(
    layers: &[BrushLayerManifest],
    fps: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &std::collections::HashMap<String, f64>,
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

    for frame in brush_hide_opacity_frames(&windows) {
        ops.push(BrushKeyframeOp::Scalar {
            path: "transform/opacity",
            time_sec: frame as f64 / fps,
            value: 0.0,
        });
    }

    let all_lack_brush_keyframes = layers.iter().all(|layer| layer.brush_keyframes.is_empty());
    if all_lack_brush_keyframes {
        // One shared default scale for all layers (no per-layer brush kfs).
        // Use the largest cross-axis so the ring covers the biggest design.
        let max_cross = layers
            .iter()
            .filter_map(|l| cross_axes.get(&l.layer_id).copied())
            .max_by(|a, b| a.partial_cmp(b).unwrap_or(std::cmp::Ordering::Equal))
            .unwrap_or(default_cross);
        let shared_scale = [
            scale_for_cross(max_cross),
            scale_for_cross(max_cross),
            100.0,
        ];
        ops.push(BrushKeyframeOp::Vec3 {
            path: "transform/scale",
            time_sec: 0.0,
            value: shared_scale,
        });
    }

    for layer in layers {
        // Per-layer cross-axis: prefer the design bounds, fall back to default.
        let layer_cross = cross_axes
            .get(&layer.layer_id)
            .copied()
            .unwrap_or(default_cross);
        let layer_scale = [
            scale_for_cross(layer_cross),
            scale_for_cross(layer_cross),
            100.0,
        ];

        if layer.brush_keyframes.is_empty()
            && !all_lack_brush_keyframes
            && let Some(first_mk) = layer.motion_keyframes.first()
        {
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec: first_mk.frame as f64 / fps,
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
            // bk.size is a PSD-native stroke size (≈ 10–22); express it
            // relative to the design cross-axis: size 10 = full cross-axis,
            // larger values stretch the ring proportionally.
            let size_ratio = bk.size / 10.0;
            let scaled_cross = layer_cross * size_ratio;
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec,
                value: [
                    scale_for_cross(scaled_cross),
                    scale_for_cross(scaled_cross),
                    100.0,
                ],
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

/// Apply `brush-manifest.json` keyframes to a persistent EffectCraft session.
pub fn session_apply_brush_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    brush_manifest_path: &Path,
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &std::collections::HashMap<String, f64>,
) -> Result<(), CompositorDomainError> {
    if !brush_manifest_path.is_file() {
        return Ok(());
    }
    let parsed_layers = parse_brush_manifest(brush_manifest_path)?;
    let ops = plan_brush_keyframes(&parsed_layers, fps_f64, fit_transform, cross_axes);
    if ops.is_empty() {
        if !parsed_layers.is_empty() {
            tracing::warn!(
                "Brush manifest {} has no keyframes; skipping brush overlay import",
                brush_manifest_path.display()
            );
        }
        return Ok(());
    }
    let brush_layer_vo = session.import_brush_overlay()?;
    let brush_layer: u32 = brush_layer_vo.value.parse().map_err(|e| {
        CompositorDomainError::Validation(format!(
            "invalid brush layer id '{}': {e}",
            brush_layer_vo.value
        ))
    })?;
    for op in ops {
        match op {
            BrushKeyframeOp::Scalar {
                path,
                time_sec,
                value,
            } => crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
                session,
                brush_layer,
                path,
                time_sec,
                value,
            )?,
            BrushKeyframeOp::Vec3 {
                path,
                time_sec,
                value,
            } => crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                brush_layer,
                path,
                time_sec,
                value,
            )?,
        }
    }
    Ok(())
}
