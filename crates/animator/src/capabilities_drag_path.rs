//! Generate deterministic, PSD-native drag keyframes and own the end-to-end
//! drag-manifest build (`drag-manifest.json` payload shaping).

use std::collections::HashMap;

use psd_shared::taxonomy_common_vo::Rect2D;

use crate::contract_animator_protocol::IDragPathGeneratorProtocol;
use crate::taxonomy_animator_constant::{
    DRAG_ARC_DISTANCE_RATIO, DRAG_MIN_SANITIZED_DIMENSION, DRAG_OFFSCREEN_MIN_DISTANCE,
    DRAG_OFFSCREEN_SCALE_FACTOR, DRAG_OVERSHOOT_RATIO, DRAG_SETTLE_PORTION, MIN_REVEAL_FRAME_SPAN,
    OPACITY_FULL, PATH_MARGIN,
};
use crate::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, DragKeyframeVO, DragManifestBuildVO, FrameRangeVO, MotionKeyframeVO,
    SimpleKeyframeVO, SimpleLayerVO, SimplePositionVO, SourceDirectionVO,
};
use crate::utility_animator_lead_in::{build_lead_in_drag_keyframe, build_lead_in_motion_keyframe};
use crate::utility_animator_silk_easing::natural_arc;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Generate eased drag paths from a source edge to PSD-native bounds.
#[derive(Debug, Clone, Copy, Default)]
pub struct DragPathAnimator;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IDragPathGeneratorProtocol for DragPathAnimator {
    fn generate_drag_path(
        &self,
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> (Vec<MotionKeyframeVO>, Vec<DragKeyframeVO>) {
        let linear_fallback = !Self::is_valid_bounds(target_bounds);
        let mut target_bounds = target_bounds;
        if linear_fallback {
            // FR-001 edge case: fall back to a valid linear path from the
            // source edge using sanitized coordinates.
            target_bounds = Self::sanitize_bounds(target_bounds);
        }

        let (target_x, target_y) = Self::center(target_bounds);
        let (start_x, start_y) =
            Self::source_point(source_direction.clone(), target_bounds, target_x, target_y);
        let duration = MIN_REVEAL_FRAME_SPAN.max(frame_range.end.value - frame_range.start.value);
        let mut motion_keyframes: Vec<MotionKeyframeVO> = Vec::new();
        let mut drag_keyframes: Vec<DragKeyframeVO> = Vec::new();

        // Lead-in frame: hold the layer at its off-screen source point one
        // frame before the drag starts so the first visible frame glides in
        // from the source edge instead of teleporting onto screen.
        if let Some(motion_keyframe) = build_lead_in_motion_keyframe(&frame_range, start_x, start_y)
        {
            motion_keyframes.push(motion_keyframe);
        }
        if let Some(drag_keyframe) = build_lead_in_drag_keyframe(&frame_range, start_x, start_y) {
            drag_keyframes.push(drag_keyframe);
        }

        for frame in frame_range.start.value..=frame_range.end.value {
            let progress = if frame == frame_range.end.value {
                1.0
            } else {
                (frame - frame_range.start.value) as f64 / duration as f64
            };
            let eased = Self::settled_progress(progress);

            if linear_fallback
                || matches!(source_direction.value.as_str(), "top" | "bottom" | "center")
            {
                let x = start_x + (target_x - start_x) * eased;
                let y = start_y + (target_y - start_y) * eased;
                drag_keyframes.push(DragKeyframeVO::new(frame, x, y));
                motion_keyframes.push(MotionKeyframeVO::new(frame, x, y, OPACITY_FULL));
            } else {
                let (x, y) = Self::apply_arc(
                    start_x,
                    start_y,
                    target_x,
                    target_y,
                    eased,
                    source_direction.value.as_str(),
                );
                drag_keyframes.push(DragKeyframeVO::new(frame, x, y));
                motion_keyframes.push(MotionKeyframeVO::new(frame, x, y, OPACITY_FULL));
            }
        }
        (motion_keyframes, drag_keyframes)
    }

    fn build_drag_manifest(
        &self,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Option<DragManifestBuildVO> {
        // End-to-end drag-manifest build: every layer carrying drag
        // keyframes becomes one entry in the simplified `drag_layers`
        // map (keyed by layer name). Each entry carries the layer's
        // animation type, source direction and the sparse keyframe list
        // (first and last drag keyframe only). `None` when no layer has
        // drag keyframes (nothing to write) — the writer converts that
        // into its domain error.
        let mut entries: Vec<SimpleLayerVO> = Vec::new();
        for layer in layers_keyframes.values() {
            // Only drag layers belong to the drag manifest; brush (and
            // "none") layers are shaped by the brush manifest instead.
            if layer.animation_type != "drag" {
                continue;
            }
            if layer.drag_keyframes.is_empty() {
                continue;
            }
            entries.push(simple_layer_from_drag(layer));
        }
        if entries.is_empty() {
            None
        } else {
            Some(DragManifestBuildVO { entries })
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl DragPathAnimator {
    /// Create a new `DragPathAnimator`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Check that all bound values are finite and dimensions are positive.
    fn is_valid_bounds(bounds: Rect2D) -> bool {
        let values = [bounds.x, bounds.y, bounds.width, bounds.height];
        values.iter().all(|v| v.is_finite()) && bounds.width > 0.0 && bounds.height > 0.0
    }

    fn sanitize_bounds(bounds: Rect2D) -> Rect2D {
        fn finite_or_zero(value: f64) -> f64 {
            if value.is_finite() { value } else { 0.0 }
        }
        Rect2D {
            x: finite_or_zero(bounds.x),
            y: finite_or_zero(bounds.y),
            width: (finite_or_zero(bounds.width)).max(DRAG_MIN_SANITIZED_DIMENSION),
            height: (finite_or_zero(bounds.height)).max(DRAG_MIN_SANITIZED_DIMENSION),
        }
    }

    fn center(bounds: Rect2D) -> (f64, f64) {
        (
            bounds.x + bounds.width / 2.0,
            bounds.y + bounds.height / 2.0,
        )
    }

    fn source_point(
        direction: SourceDirectionVO,
        bounds: Rect2D,
        target_x: f64,
        target_y: f64,
    ) -> (f64, f64) {
        let margin = (DRAG_OFFSCREEN_MIN_DISTANCE)
            .max(bounds.width * DRAG_OFFSCREEN_SCALE_FACTOR)
            .max(bounds.height * DRAG_OFFSCREEN_SCALE_FACTOR);
        match direction.value.as_str() {
            "left" => (target_x - margin, target_y),
            "right" => (target_x + margin, target_y),
            "top" => (target_x, target_y - margin),
            "bottom" => (target_x, target_y + margin),
            "top-left" => (target_x - margin, target_y - margin),
            "top-right" => (target_x + margin, target_y - margin),
            "bottom-left" => (target_x - margin, target_y + margin),
            "bottom-right" => (target_x + margin, target_y + margin),
            _ => (target_x, target_y),
        }
    }

    /// Ease toward the target, overshoot subtly, then settle exactly at 1.0.
    fn settled_progress(progress: f64) -> f64 {
        let clamped = (progress).clamp(0.0, 1.0);
        let settle_start = 1.0 - DRAG_SETTLE_PORTION;
        if clamped < settle_start {
            // AN-13: minimum-jerk travel gives continuous velocity and
            // acceleration at lift-off and braking, the standard trajectory
            // used for natural point-to-point motion.
            let travel = clamped / settle_start;
            let t = travel;
            t * t * t * (t * (t * 6.0 - 15.0) + 10.0)
        } else {
            let settle = (clamped - settle_start) / DRAG_SETTLE_PORTION;
            // One positive sine lobe starts and ends at the exact destination.
            1.0 + (std::f64::consts::PI * settle).sin() * DRAG_OVERSHOOT_RATIO
        }
    }

    fn apply_arc(
        start_x: f64,
        start_y: f64,
        target_x: f64,
        target_y: f64,
        progress: f64,
        source: &str,
    ) -> (f64, f64) {
        let distance = (target_x - start_x).hypot(target_y - start_y);
        let arc_strength = (PATH_MARGIN / 2.0).min(distance * DRAG_ARC_DISTANCE_RATIO);
        let arc = natural_arc(progress) * arc_strength;
        let x = start_x + (target_x - start_x) * progress;
        let y = start_y + (target_y - start_y) * progress;
        if source == "left" || source == "right" {
            let offset = arc;
            (x, y + offset)
        } else {
            (x, y)
        }
    }
}

/// Build the simplified [`SimpleLayerVO`] for a layer from its drag
/// keyframes: only the first and last keyframe are kept.
fn simple_layer_from_drag(layer: &AnimatorLayerManifestVO) -> SimpleLayerVO {
    SimpleLayerVO {
        name: layer.name.clone(),
        layer_id: layer.layer_id.clone(),
        animation_type: layer.animation_type.clone(),
        direction: Some(layer.source_direction.value.clone()),
        keyframes: sparse_drag_keyframes(layer),
    }
}

/// Reduce a layer's drag keyframes to the sparse keyframe list (first and
/// last only).
fn sparse_drag_keyframes(layer: &AnimatorLayerManifestVO) -> Vec<SimpleKeyframeVO> {
    let kfs = &layer.drag_keyframes;
    if kfs.is_empty() {
        return Vec::new();
    }
    let selected: Vec<&DragKeyframeVO> = if kfs.len() > 1 {
        vec![&kfs[0], &kfs[kfs.len() - 1]]
    } else {
        vec![&kfs[0]]
    };
    selected
        .into_iter()
        .map(|kf| SimpleKeyframeVO {
            frame: kf.frame,
            opacity: 1.0,
            scale: 0.0,
            position: SimplePositionVO {
                x: kf.x,
                y: kf.y,
                z: 0.0,
            },
        })
        .collect()
}
