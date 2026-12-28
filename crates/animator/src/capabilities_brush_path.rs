//! Generate deterministic, PSD-native brush reveal keyframes and own the
//! end-to-end brush-manifest build (`brush-manifest.json` payload shaping).

use std::collections::HashMap;

use psd_shared::taxonomy_common_constant::BRUSH_RING_CROSS_SCALE;
use psd_shared::taxonomy_common_vo::Rect2D;

use crate::contract_animator_protocol::IAnimateBrushProtocol;
use crate::taxonomy_animator_constant::{
    BRUSH_ASSET_SIZE_PX, BRUSH_RING_CLEARANCE_RATIO, BRUSH_SIZE_BASE, BRUSH_SIZE_PROGRESS_SCALE,
    BRUSH_SIZE_PULSE_RATIO, BRUSH_SWEEP_OVERSHOOT_RATIO, BRUSH_WOBBLE_RATIO, MIN_REVEAL_FRAME_SPAN,
    OPACITY_FULL,
};
use crate::taxonomy_animator_error::{AnimatorDomainError, BrushPathError};
use crate::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, BrushKeyframeVO, BrushManifestBuildVO, FrameRangeVO, MotionKeyframeVO,
    SimpleKeyframeVO, SimpleLayerVO, SimplePositionVO,
};
use crate::utility_animator_lead_in::{
    build_lead_in_brush_keyframe, build_lead_in_motion_keyframe,
};
use crate::utility_animator_silk_easing::silk_ease;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Generate a longest-axis brush sweep across and beyond PSD-native layer bounds.
#[derive(Debug, Clone, Copy, Default)]
pub struct BrushPathAnimator;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IAnimateBrushProtocol for BrushPathAnimator {
    fn generate_brush_path(
        &self,
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> Result<(Vec<MotionKeyframeVO>, Vec<BrushKeyframeVO>), AnimatorDomainError> {
        // Reject when the sweep path cannot be resolved (FR-002 error case).
        let values = [
            layer_bounds.x,
            layer_bounds.y,
            layer_bounds.width,
            layer_bounds.height,
        ];
        if !values.iter().all(|v| v.is_finite()) {
            return Err(AnimatorDomainError::from(BrushPathError::new(format!(
                "Unresolvable brush path: non-finite bound values \
                 ({}, {}, {}, {}).",
                layer_bounds.x, layer_bounds.y, layer_bounds.width, layer_bounds.height
            ))));
        }
        if layer_bounds.width <= 0.0 || layer_bounds.height <= 0.0 {
            return Err(AnimatorDomainError::from(BrushPathError::new(format!(
                "Unresolvable brush path: zero-dimension bounds \
                 ({}x{}); cannot determine sweep axis.",
                layer_bounds.width, layer_bounds.height
            ))));
        }
        let center_x = layer_bounds.x + layer_bounds.width / 2.0;
        let center_y = layer_bounds.y + layer_bounds.height / 2.0;
        let horizontal = layer_bounds.width >= layer_bounds.height;
        let sweep_length = layer_bounds.width.max(layer_bounds.height);
        let cross_length = layer_bounds.width.min(layer_bounds.height);
        let overshoot = (sweep_length * BRUSH_SWEEP_OVERSHOOT_RATIO)
            .max(cross_length * BRUSH_RING_CLEARANCE_RATIO);
        let (start_x, start_y, end_x, end_y) = if horizontal {
            (
                layer_bounds.x - overshoot,
                center_y,
                layer_bounds.x + layer_bounds.width + overshoot,
                center_y,
            )
        } else {
            (
                center_x,
                layer_bounds.y - overshoot,
                center_x,
                layer_bounds.y + layer_bounds.height + overshoot,
            )
        };
        let duration = MIN_REVEAL_FRAME_SPAN.max(frame_range.end.value - frame_range.start.value);
        let mut motion_keyframes: Vec<MotionKeyframeVO> = Vec::new();
        let mut brush_keyframes: Vec<BrushKeyframeVO> = Vec::new();

        // Lead-in frame: hold the layer at rest (zero pressure) one frame
        // before the reveal starts so the brush glides in from outside the design.
        if let Some(motion_keyframe) = build_lead_in_motion_keyframe(&frame_range, start_x, start_y)
        {
            motion_keyframes.push(motion_keyframe);
        }
        if let Some(brush_keyframe) =
            build_lead_in_brush_keyframe(&frame_range, start_x, start_y, BRUSH_SIZE_BASE)
        {
            brush_keyframes.push(brush_keyframe);
        }

        for frame in frame_range.start.value..=frame_range.end.value {
            let progress = if frame == frame_range.end.value {
                1.0
            } else {
                (frame - frame_range.start.value) as f64 / duration as f64
            };
            let eased = silk_ease(progress);
            let mut x = start_x + (end_x - start_x) * eased;
            let mut y = start_y + (end_y - start_y) * eased;
            // AN-17: a deterministic perpendicular stroke wobble is strongest
            // mid-stroke and exactly zero at both endpoints. Brush size breathes
            // once with the gesture while reveal pressure remains monotonic.
            let envelope = (std::f64::consts::PI * progress).sin();
            let wobble = (2.0 * std::f64::consts::PI * progress).sin()
                * envelope
                * sweep_length
                * BRUSH_WOBBLE_RATIO;
            if horizontal {
                y += wobble;
            } else {
                x += wobble;
            }
            let size_pulse = 1.0 + BRUSH_SIZE_PULSE_RATIO * envelope;
            brush_keyframes.push(BrushKeyframeVO::new(
                frame,
                eased,
                (BRUSH_SIZE_BASE + eased * BRUSH_SIZE_PROGRESS_SCALE) * size_pulse,
                OPACITY_FULL,
            ));
            motion_keyframes.push(MotionKeyframeVO::new(frame, x, y, OPACITY_FULL));
        }
        Ok((motion_keyframes, brush_keyframes))
    }

    fn build_brush_manifest(
        &self,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Option<BrushManifestBuildVO> {
        // End-to-end brush-manifest build: every layer carrying motion
        // keyframes becomes one entry in the simplified `brush_layers`
        // map (keyed by layer name). Each entry carries the layer's
        // animation type, source direction and the sparse keyframe list
        // (first and last motion keyframe only). `None` when no layer has
        // motion keyframes (nothing to write) — the writer converts that
        // into its domain error.
        let mut entries: Vec<SimpleLayerVO> = Vec::new();
        for layer in layers_keyframes.values() {
            // Only brush layers belong to the brush manifest; drag (and
            // "none") layers are shaped by the drag manifest instead.
            if layer.animation_type != "brush" {
                continue;
            }
            if layer.motion_keyframes.is_empty() {
                continue;
            }
            entries.push(simple_layer_from_motion(layer));
        }
        if entries.is_empty() {
            None
        } else {
            Some(BrushManifestBuildVO { entries })
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl BrushPathAnimator {
    /// Create a new `BrushPathAnimator`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}

/// Build the simplified [`SimpleLayerVO`] for a layer from its motion
/// keyframes: only the first and last keyframe are kept.
fn simple_layer_from_motion(layer: &AnimatorLayerManifestVO) -> SimpleLayerVO {
    SimpleLayerVO {
        name: layer.name.clone(),
        layer_id: layer.layer_id.clone(),
        animation_type: layer.animation_type.clone(),
        direction: Some(layer.source_direction.value.clone()),
        keyframes: sparse_motion_keyframes(layer),
    }
}

/// Reduce a layer's motion keyframes to the sparse keyframe list (first and
/// last only).
fn sparse_motion_keyframes(layer: &AnimatorLayerManifestVO) -> Vec<SimpleKeyframeVO> {
    let kfs = &layer.motion_keyframes;
    if kfs.is_empty() {
        return Vec::new();
    }
    let selected: Vec<&MotionKeyframeVO> = if kfs.len() > 1 {
        vec![&kfs[0], &kfs[kfs.len() - 1]]
    } else {
        vec![&kfs[0]]
    };
    let scale = brush_layer_scale(layer);
    selected
        .into_iter()
        .map(|mk| SimpleKeyframeVO {
            frame: mk.frame,
            opacity: mk.opacity,
            scale,
            position: SimplePositionVO {
                x: mk.x,
                y: mk.y,
                z: 0.0,
            },
        })
        .collect()
}

/// Scale the brush to leave clearance inside the ring across the design.
fn brush_layer_scale(layer: &AnimatorLayerManifestVO) -> f64 {
    let cross = if layer.bounds.width >= layer.bounds.height {
        layer.bounds.height
    } else {
        layer.bounds.width
    };
    cross * BRUSH_RING_CROSS_SCALE / BRUSH_ASSET_SIZE_PX * 100.0
}
