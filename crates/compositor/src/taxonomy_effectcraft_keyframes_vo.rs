//! Shared keyframe VO helpers for the EffectCraft runner utilities.
//!
//! Pure frame-window and manifest-parsing helpers shared across runner
//! utilities, grouped under [`EffectcraftKeyframes`]. Imports only sibling
//! `taxonomy_compositor_*` modules, keeping the crate dependency graph
//! acyclic (taxonomy → taxonomy). All referenced types
//! (`BrushLayerManifest`, `BrushKeyframeVO`, `MotionKeyframeVO`,
//! `ParsedDragLayer`, `ParsedDragKeyframe`) come from sibling taxonomy
//! modules, never from contract/capabilities/agent.

use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{
    BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO, ParsedDragKeyframe, ParsedDragLayer,
};
use serde_json::Value;
use std::path::Path;

/// Pure frame-window and manifest-parsing helpers shared across the
/// EffectCraft runner utilities.
pub struct EffectcraftKeyframes;

impl EffectcraftKeyframes {
    /// Merge overlapping or adjacent inclusive non-negative frame windows `[start, end]`.
    fn merge_active_frame_windows(windows: &[(i64, i64)]) -> Vec<(i64, i64)> {
        let mut sorted: Vec<(i64, i64)> = windows
            .iter()
            .copied()
            .map(|(a, b)| if a <= b { (a, b) } else { (b, a) })
            .filter(|&(_, end)| end >= 0)
            .map(|(start, end)| (start.max(0), end))
            .collect();
        sorted.sort_unstable();
        let mut merged: Vec<(i64, i64)> = Vec::with_capacity(sorted.len());
        for (start, end) in sorted {
            if let Some(last) = merged.last_mut()
                && start <= last.1.saturating_add(1)
            {
                last.1 = last.1.max(end);
                continue;
            }
            merged.push((start, end));
        }
        merged
    }

    /// Parse `drag-manifest.json` with strict field validation.
    pub(crate) fn parse_drag_manifest_layers(
        path: &Path,
    ) -> Result<Vec<ParsedDragLayer>, CompositorDomainError> {
        let content = std::fs::read_to_string(path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read drag manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid drag manifest JSON: {e}"))
        })?;
        let drag_layers = value
            .get("drag_layers")
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation("drag_layers array not found".to_owned())
            })?;
        drag_layers
            .iter()
            .map(|layer| {
                let layer_id = layer
                    .get("layer_id")
                    .and_then(|v| v.as_str())
                    .ok_or_else(|| {
                        CompositorDomainError::Validation("drag layer missing layer_id".to_owned())
                    })?
                    .to_owned();
                let drag_keyframes_array = layer
                    .get("drag_keyframes")
                    .and_then(|v| v.as_array())
                    .ok_or_else(|| {
                    CompositorDomainError::Validation("drag_keyframes array not found".to_owned())
                })?;
                let drag_keyframes = drag_keyframes_array
                    .iter()
                    .map(|kf| {
                        let frame = kf.get("frame").and_then(|v| v.as_u64()).ok_or_else(|| {
                            CompositorDomainError::Validation(
                                "invalid drag keyframe frame".to_owned(),
                            )
                        })?;
                        let x = kf.get("x").and_then(|v| v.as_f64()).ok_or_else(|| {
                            CompositorDomainError::Validation("invalid drag keyframe x".to_owned())
                        })?;
                        let y = kf.get("y").and_then(|v| v.as_f64()).ok_or_else(|| {
                            CompositorDomainError::Validation("invalid drag keyframe y".to_owned())
                        })?;
                        Ok(ParsedDragKeyframe { frame, x, y })
                    })
                    .collect::<Result<Vec<_>, CompositorDomainError>>()?;
                Ok(ParsedDragLayer {
                    layer_id,
                    drag_keyframes,
                })
            })
            .collect()
    }

    /// Coalesce overlapping or adjacent `[first_frame, last_frame]` drag windows
    /// so consecutive/overlapping drags do not overwrite each other's opacity
    /// keyframes on the shared cursor layer.
    pub(crate) fn coalesce_drag_windows(windows: &[(u64, u64)]) -> Vec<(u64, u64)> {
        if windows.is_empty() {
            return Vec::new();
        }
        let mut sorted = windows.to_vec();
        sorted.sort_unstable();
        let mut merged: Vec<(u64, u64)> = Vec::with_capacity(sorted.len());
        for (start, end) in sorted {
            if let Some(last) = merged.last_mut()
                && start <= last.1.saturating_add(1)
            {
                last.1 = last.1.max(end);
            } else {
                merged.push((start, end));
            }
        }
        merged
    }

    /// Parse `brush-manifest.json` into typed layer entries.
    pub fn parse_brush_manifest(
        path: &Path,
    ) -> Result<Vec<BrushLayerManifest>, CompositorDomainError> {
        let content = std::fs::read_to_string(path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read brush manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid brush manifest JSON: {e}"))
        })?;
        Self::parse_brush_manifest_value(&value)
    }

    /// Compute non-negative frame indices where `brush.png` must be hidden
    /// (`transform/opacity = 0.0`) outside active brush stroke windows.
    ///
    /// Emits frame `0` (if the first window starts after frame `1`), `start - 1`
    /// before each window when `start > 0`, and `end + 1` after each window,
    /// deduplicating shared 1-frame gap boundaries.
    #[must_use]
    pub fn brush_hide_opacity_frames(windows: &[(i64, i64)]) -> Vec<i64> {
        let merged = Self::merge_active_frame_windows(windows);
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

    /// Parse a keyframe opacity value as a unit scalar (`0.0..=1.0`), defaulting
    /// to `1.0` and clamping out-of-range values.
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
                            let opacity = Self::parse_unit_opacity(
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
                            let opacity = Self::parse_unit_opacity(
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
}
