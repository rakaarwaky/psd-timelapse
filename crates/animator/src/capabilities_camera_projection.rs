//! End-to-end camera projection capability for the Animator feature.
//!
//! Owns the entire camera-manifest computation: scene → output framing,
//! sparse target-frame sampling, per-frame camera state math (intro/hold,
//! per-layer tracking, layer-transition blending, outro settle), and the
//! authoritative 3D-layer whitelist. Exposed through
//! [`ICameraProjectionProtocol`]; the runner and manifest writer stay
//! agnostic to how the numbers are produced.
//!
//! Per-layer geometry targeting ([`camera_target_for_layer`]) and motion
//! keyframe selection ([`manifest_motion_keyframe`]) live in this module as
//! capability-private helpers (single-consumer; extract to a utility module
//! only if reused across capabilities).
//!
//! ## Sparse-keyframe contract
//!
//! The build path samples the camera curve at sparse target frames only
//! (intro boundaries, layer start/end frames, transition windows, and the
//! outro lead). Consumers of `camera-manifest.json` MUST evaluate the full
//! timeline per frame via `compute_frame_camera_transform` instead of
//! interpolating between sparse keys: the spring blend, intro hold, and
//! outro settle/residual curves have kinks at unsampled frames that
//! linear interpolation would not reproduce.

use std::borrow::Cow;
use std::collections::HashMap;

use psd_scripting::ScriptingManifest;
use psd_scripting::taxonomy_scripting_constant::{INTRO_DURATION, INTRO_ZOOM_DURATION};
use psd_shared::{Vector3, as_float};
use serde_json::Value;

use crate::contract_animator_protocol::ICameraProjectionProtocol;
use crate::taxonomy_animator_camera_vo::{CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
use crate::taxonomy_animator_constant::{
    CAMERA_FOLLOW_THROUGH_FRAMES, CAMERA_ZOOM_BASE, CAMERA_ZOOM_MAX, CAMERA_ZOOM_MIN,
    CAMERA_ZOOM_REL_SIZE_REF, CAMERA_ZOOM_REL_SIZE_SPAN, CANONICAL_ANIMATOR_HEIGHT,
    CANONICAL_ANIMATOR_WIDTH, CANVAS_CENTER_X, CANVAS_CENTER_Y, DEFAULT_CAMERA_DISTANCE,
    DEFAULT_FOCAL_LENGTH, OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_LEAD_FRAMES,
    OUTRO_CAMERA_RESIDUAL_ZOOM, OUTRO_CAMERA_SETTLE_FRAMES, OUTRO_DRIFT_FALLBACK_RATIO_X,
    OUTRO_DRIFT_FALLBACK_RATIO_Y, OUTRO_DRIFT_GAIN_X, OUTRO_DRIFT_GAIN_Y, SAFE_ZONE_FIT_FACTOR,
    SENSOR_HEIGHT_MM, SPRING_RESPONSE, TRANSITION_EXTRA_FRAMES, TRANSITION_FRAME_SPAN,
    TRANSITION_MIN_FRAMES,
};
use crate::taxonomy_animator_error::AnimatorDomainError;
use crate::taxonomy_animator_vo::{AnimatorLayerManifestVO, CameraManifestBuildVO, LayerImageMap};
use crate::utility_animator_silk_easing::silk_ease_f32;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// End-to-end camera projection capability.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesCameraProjection;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICameraProjectionProtocol for CapabilitiesCameraProjection {
    fn build_camera_manifest(
        &self,
        manifest: &ScriptingManifest,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Result<CameraManifestBuildVO, AnimatorDomainError> {
        self.compute_build(manifest, layers_keyframes)
    }

    fn compute_frame_camera_transform(
        &self,
        manifest_layers: &[Value],
        layer_images: &LayerImageMap,
        animator_layers: &HashMap<String, Value>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&CameraTimeline>,
    ) -> Result<CameraTransformKeyframe, AnimatorDomainError> {
        Ok(compute_frame_camera_state(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            framing,
            silk_ease_f32,
            timeline,
        ))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCameraProjection {
    /// Build the in-memory camera payload (framing + keyframes + timeline +
    /// 3D layers) from the scripting manifest and per-layer keyframes.
    ///
    /// Pixel-map bounds are not available on this path, so layer
    /// targeting falls back to the manifest geometry. The per-frame
    /// `compute_frame_camera_transform` path accepts real `layer_images`;
    /// the two paths agree only while pixel bounds equal manifest
    /// bounds (see the runner's raster extraction invariant).
    ///
    /// # Errors
    ///
    /// Fails with `AnimatorDomainError` when a layer VO cannot be
    /// serialised (no silent empty-object fallback).
    pub fn compute_build(
        &self,
        manifest: &ScriptingManifest,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Result<CameraManifestBuildVO, AnimatorDomainError> {
        let (scene_size, scene_origin) = scene_bounds_from_layers(manifest);
        let output_size: (u32, u32) = (
            (CANONICAL_ANIMATOR_WIDTH.round() as u32).max(1),
            (CANONICAL_ANIMATOR_HEIGHT.round() as u32).max(1),
        );
        let doc_width = output_size.0.max(1) as f32;
        let doc_height = output_size.1.max(1) as f32;
        let scene_fit_scale = (doc_width / scene_size.0.max(1) as f32)
            .min(doc_height / scene_size.1.max(1) as f32)
            * SAFE_ZONE_FIT_FACTOR;

        let framing = CameraFramingConfig {
            scene_size,
            scene_origin,
            scene_scale: scene_fit_scale,
            camera_distance: DEFAULT_CAMERA_DISTANCE,
            target_center: (CANVAS_CENTER_X, CANVAS_CENTER_Y),
            output_size,
            focal_length: DEFAULT_FOCAL_LENGTH,
        };

        let manifest_layers_json = manifest_to_json_layers(manifest);
        let empty_images: LayerImageMap = HashMap::new();
        let mut animator_layers_json: HashMap<String, Value> = HashMap::new();
        for (id, layer_vo) in layers_keyframes {
            // Serialisation failures surface as a domain error instead of
            // silently degrading the layer to an empty object (which would
            // make brush tracking fall back to static bounds centers).
            let value = serde_json::to_value(layer_vo).map_err(|err| {
                AnimatorDomainError::from(format!(
                    "Failed to serialise animator layer '{id}': {err}"
                ))
            })?;
            animator_layers_json.insert(id.clone(), value);
        }

        let timeline = CameraTimeline::from_manifest_layers(&manifest_layers_json);
        let target_frames = sparse_target_frames(&timeline, manifest.total_frames);

        let mut camera_transform_keyframes: Vec<CameraTransformKeyframe> =
            Vec::with_capacity(target_frames.len());
        for frame_index in target_frames {
            let transform = compute_frame_camera_state(
                &manifest_layers_json,
                &empty_images,
                &animator_layers_json,
                frame_index,
                &framing,
                silk_ease_f32,
                Some(&timeline),
            );
            camera_transform_keyframes.push(transform);
        }

        let mut populated = timeline.clone();
        populated.populate_phases(&camera_transform_keyframes);

        let three_d_layers =
            Self::three_d_layer_names(&manifest_layers_json, &animator_layers_json);

        Ok(CameraManifestBuildVO {
            framing,
            camera_transform_keyframes,
            camera_timeline: populated,
            three_d_layers,
        })
    }

    /// Return the complete set of layer names that MUST have `threeD`
    /// enabled so the 3D camera can correctly frame/spotlight the design.
    ///
    /// Every manifest layer (animated and static alike) plus the
    /// brush-reveal capsule shape layers (`BrushReveal_{layer_id}`) is
    /// included — no exceptions. This is the single authoritative source
    /// for which layers participate in 3D.
    ///
    /// The compositor creates the capsule matte layers for every layer
    /// that carries motion keyframes (brush *and* drag), so motion is
    /// resolved from the animator keyframes rather than the manifest
    /// `layers` array, which does not carry a `motion_keyframes` key.
    ///
    /// Names are deduplicated in a single `seen` set keyed by display
    /// name: the downstream 3D consumer addresses layers by display
    /// name, so duplicate manifest layer names collapse to one entry by
    /// design (precondition: the manifest layer display names are
    /// unique; `BrushReveal_{id}` capsule names are keyed by id and
    /// never collide with display names).
    ///
    /// # Arguments
    /// * `manifest_layers` — the parsed scripting-manifest `layers` array.
    /// * `animator_layers` — animator-generated keyframes keyed by layer id;
    ///   their `motion_keyframes` presence drives the capsule whitelist.
    #[must_use]
    pub fn three_d_layer_names(
        manifest_layers: &[Value],
        animator_layers: &HashMap<String, Value>,
    ) -> Vec<String> {
        let mut names: Vec<String> = Vec::new();
        let mut seen: std::collections::HashSet<String> = std::collections::HashSet::new();

        for layer in manifest_layers {
            let layer_id = layer.get("id").and_then(Value::as_str).unwrap_or_default();
            let layer_name = layer
                .get("name")
                .and_then(Value::as_str)
                .unwrap_or(layer_id);

            // 1) All manifest PSD layers (base + animated) get 3D so they
            //    follow the camera pan/zoom uniformly.
            if !layer_name.is_empty() && seen.insert(layer_name.to_owned()) {
                names.push(layer_name.to_owned());
            }

            // 2) Brush-reveal capsule shape layers are created by the
            //    compositor with the name `BrushReveal_{layer_id}` (note:
            //    the *id*, not the display name). They are alpha track
            //    mattes, so they must be 3D or the matte stays in 2D space
            //    while the camera moves, breaking the spotlight framing.
            //    Capsules are spawned for every layer that has motion
            //    keyframes (any animation type that animates, i.e. not
            //    `none`), resolved from the animator keyframe map — the
            //    manifest JSON layers above intentionally carry no
            //    `motion_keyframes` key.
            let animation_type = animation_type_of(layer);
            let layer_id = layer.get("id").and_then(Value::as_str).unwrap_or_default();
            let has_motion = animation_type != "none"
                && animator_layers
                    .get(layer_id)
                    .and_then(|v| v.get("motion_keyframes"))
                    .and_then(Value::as_array)
                    .map(|kfs| !kfs.is_empty())
                    .unwrap_or(false);
            if has_motion && !layer_id.is_empty() {
                let shape_name = format!("BrushReveal_{layer_id}");
                if seen.insert(shape_name.clone()) {
                    names.push(shape_name);
                }
            }
        }

        names
    }
}

/// Read and normalise the `animation_type` key of a parsed manifest layer
/// (single parse site shared by [`three_d_layer_names`] and
/// [`camera_target_for_layer`], so the two cannot drift).
#[must_use]
fn animation_type_of(layer: &Value) -> String {
    layer
        .get("animation_type")
        .and_then(Value::as_str)
        .unwrap_or("none")
        .to_lowercase()
}

/// Select the last Animator motion keyframe at or before `frame_index`
/// (floor/hold semantics — no interpolation between keyframes), clamped to
/// the first/last keyframe. Keyframes must be sorted ascending by frame;
/// fractional frame values are truncated to `usize`.
fn manifest_motion_keyframe(animator_layer: &Value, frame_index: usize) -> Option<&Value> {
    let raw_keyframes = animator_layer
        .get("motion_keyframes")
        .and_then(Value::as_array)?;
    if raw_keyframes.is_empty() {
        return None;
    }
    let first_kf = &raw_keyframes[0];
    if frame_index < as_float(first_kf.get("frame"), 0.0) as usize {
        return Some(first_kf);
    }
    let last_kf = raw_keyframes.last()?;
    if frame_index > as_float(last_kf.get("frame"), 0.0) as usize {
        return Some(last_kf);
    }
    for kf in raw_keyframes.iter().rev() {
        if as_float(kf.get("frame"), 0.0) as usize <= frame_index {
            return Some(kf);
        }
    }
    raw_keyframes.first()
}

/// Compute a camera target from native layer geometry and active motion.
fn camera_target_for_layer(
    manifest_layer: &Value,
    layer_images: &LayerImageMap,
    animator_layers: &HashMap<String, Value>,
    frame_index: usize,
    scene_size: (u32, u32),
    ease: fn(f32) -> f32,
    final_end_frame: Option<usize>,
) -> (f32, f32, f32) {
    let raw_name = manifest_layer
        .get("name")
        .and_then(Value::as_str)
        .unwrap_or("");
    let clean_name = raw_name.split('\0').next().unwrap_or_default();
    let layer_id = manifest_layer
        .get("id")
        .and_then(Value::as_str)
        .unwrap_or(clean_name)
        .to_owned();
    // Prefer pixel-map bounds when present; otherwise fall back to this
    // layer's own manifest geometry so the camera can track each animated
    // layer even when no pixel map is available. Manifest bounds are
    // parsed in floating point directly: off-canvas layers have negative
    // origins, and round-tripping them through an unsigned type would
    // silently clamp them to 0 and shift the camera target.
    let (bounds_center, layer_span): ((f32, f32), (f32, f32)) = layer_images
        .get(&layer_id)
        .map(|(b, _)| {
            let (left, top, right, bottom) = *b;
            (
                (
                    (left as f32 + right as f32) / 2.0,
                    (top as f32 + bottom as f32) / 2.0,
                ),
                (
                    (right as f32 - left as f32).abs(),
                    (bottom as f32 - top as f32).abs(),
                ),
            )
        })
        .unwrap_or_else(|| {
            let b = manifest_layer
                .get("bounds")
                .cloned()
                .unwrap_or_else(|| serde_json::json!({}));
            let x = b.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
            let y = b.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
            let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
            let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0) as f32;
            ((x + w / 2.0, y + h / 2.0), (w.abs(), h.abs()))
        });
    let (center_x_f, center_y_f) = bounds_center;
    let mut center_x = center_x_f;
    let mut center_y = center_y_f;
    let layer_w = layer_span.0;
    let layer_h = layer_span.1;
    let anim_type = animation_type_of(manifest_layer);
    if anim_type == "none" {
        return (center_x, center_y, 1.0);
    }

    // Reveal start of the manifest layer's visible range: the lead-in
    // hold keyframe (the `frame <= reveal_start - 1` hold emitted before
    // the reveal window) pins the layer at its off-screen source point,
    // which would pull the camera far away from the layer during the
    // intro/hold. Track a lead-in hold keyframe at the layer bounds
    // center instead, so the camera frames the layer's target position
    // while the reveal glides in.
    let raw_vr = manifest_layer.get("visible_range");
    let reveal_start = raw_vr
        .and_then(Value::as_array)
        .filter(|vr| vr.len() == 2)
        .map(|vr| as_float(vr.first(), 0.0) as i64)
        .unwrap_or(0);
    if anim_type == "brush" {
        let empty = Value::Object(Default::default());
        let animator_layer = animator_layers.get(&layer_id).unwrap_or(&empty);
        if let Some(keyframe) = manifest_motion_keyframe(animator_layer, frame_index)
            && as_float(keyframe.get("frame"), 0.0) as i64 > reveal_start.saturating_sub(1)
        {
            center_x = as_float(keyframe.get("x"), center_x);
            center_y = as_float(keyframe.get("y"), center_y);
        }
    } else if anim_type == "drag" {
        let source_dir = manifest_layer
            .get("source_direction")
            .and_then(Value::as_str)
            .unwrap_or("center")
            .to_lowercase();
        let raw_vr = manifest_layer.get("visible_range");
        if let Some(vr) = raw_vr.and_then(Value::as_array)
            && vr.len() == 2
        {
            let v_start = as_float(vr.first(), 0.0) as usize;
            let v_end = as_float(vr.get(1), 0.0) as usize;
            let duration = std::cmp::max(1, v_end.saturating_sub(v_start));
            let prog = ((frame_index as f32 - v_start as f32) / duration as f32).clamp(0.0, 1.0);
            let offset_y = layer_h.max(1.0_f32);
            let offset_x = layer_w.max(1.0_f32);
            let mut start_focus_x = center_x;
            let mut start_focus_y = center_y;
            if source_dir.contains("bottom") {
                start_focus_y = center_y + offset_y;
            } else if source_dir.contains("top") {
                start_focus_y = center_y - offset_y;
            }
            if source_dir.contains("right") {
                start_focus_x = center_x + offset_x;
            } else if source_dir.contains("left") {
                start_focus_x = center_x - offset_x;
            }
            center_x = start_focus_x + (center_x - start_focus_x) * ease(prog);
            center_y = start_focus_y + (center_y - start_focus_y) * ease(prog);
        }
    }

    let diag = layer_w.hypot(layer_h);
    let scene_diag = (scene_size.0 as f32).hypot(scene_size.1 as f32);
    let rel_size = diag / scene_diag.max(1.0);

    let mut zoom = CAMERA_ZOOM_BASE
        + (CAMERA_ZOOM_REL_SIZE_REF - rel_size).clamp(0.0f32, CAMERA_ZOOM_REL_SIZE_SPAN);

    let raw_vr = manifest_layer.get("visible_range");
    if let (Some(final_end), Some(vr)) = (final_end_frame, raw_vr.and_then(Value::as_array))
        && vr.len() == 2
    {
        let end_frame = as_float(vr.get(1), 0.0) as usize;
        if end_frame >= final_end {
            let outro_start = end_frame.saturating_sub(OUTRO_CAMERA_LEAD_FRAMES);
            if frame_index > outro_start {
                let t = ((frame_index - outro_start) as f32 / OUTRO_CAMERA_SETTLE_FRAMES as f32)
                    .clamp(0.0, 1.0);
                let smooth = t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
                let residual = (t * std::f32::consts::PI).sin().abs();
                zoom = zoom * (1.0 - smooth) + smooth + OUTRO_CAMERA_RESIDUAL_ZOOM * residual;
                let scene_center_x = scene_size.0 as f32 / 2.0;
                let scene_center_y = scene_size.1 as f32 / 2.0;
                let drift_x = ((scene_center_x - center_x) * OUTRO_DRIFT_GAIN_X)
                    .clamp(-OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_DRIFT_MAX);
                let drift_y = ((scene_center_y - center_y) * OUTRO_DRIFT_GAIN_Y)
                    .clamp(-OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_DRIFT_MAX);
                // "Always drift a little" even for scene-centred layers, but
                // with a magnitude-preserving smooth blend: the fallback nudge
                // replaces only the low-magnitude core instead of jumping to a
                // fixed value, so the drift field stays continuous with
                // layer position. Direction is preserved (signum) so a
                // centred layer nudges toward the existing edge, and y is
                // biased upward (negative) for the aesthetic top-bias.
                let drift_x = drift_x
                    .abs()
                    .max(OUTRO_CAMERA_DRIFT_MAX * OUTRO_DRIFT_FALLBACK_RATIO_X)
                    * drift_x.signum();
                let drift_y = -drift_y
                    .abs()
                    .max(OUTRO_CAMERA_DRIFT_MAX * OUTRO_DRIFT_FALLBACK_RATIO_Y)
                    * drift_y.signum();
                center_x += drift_x * residual;
                center_y += drift_y * residual;
            }
        }
    }

    (center_x, center_y, zoom)
}

/// Compute scene size and origin as the bounding box of all layer `bounds`
/// fields in the scripting manifest. Returns `((1, 1), (0, 0))` when the
/// manifest has no layers so the canvas mapping remains well-defined.
///
/// The origin is signed: PSD layers routinely extend past the canvas
/// origin, so a negative offset must be preserved rather than clamped to
/// zero.
#[must_use]
fn scene_bounds_from_layers(manifest: &ScriptingManifest) -> ((u32, u32), (i32, i32)) {
    if manifest.layers.is_empty() {
        return ((1, 1), (0, 0));
    }
    let mut min_x = f64::MAX;
    let mut min_y = f64::MAX;
    let mut max_x = f64::MIN;
    let mut max_y = f64::MIN;
    for layer in &manifest.layers {
        let b = layer.bounds;
        min_x = min_x.min(b.x);
        min_y = min_y.min(b.y);
        max_x = max_x.max(b.x + b.width);
        max_y = max_y.max(b.y + b.height);
    }
    let scene_width = (max_x - min_x)
        .max(1.0)
        .round()
        .clamp(u32::MIN as f64, u32::MAX as f64) as u32;
    let scene_height = (max_y - min_y)
        .max(1.0)
        .round()
        .clamp(u32::MIN as f64, u32::MAX as f64) as u32;
    let scene_size = (scene_width, scene_height);
    let scene_origin = (min_x.round() as i32, min_y.round() as i32);
    (scene_size, scene_origin)
}

/// Convert scripting manifest layers to the `Value` array shape consumed by
/// the camera projection math (reads `animation_type`, `visible_range`,
/// `bounds`, `source_direction`, and `name` keys).
fn manifest_to_json_layers(manifest: &ScriptingManifest) -> Vec<Value> {
    manifest
        .layers
        .iter()
        .map(|layer| {
            serde_json::json!({
                "id": layer.id,
                "name": layer.name,
                "animation_type": layer.animation_type,
                "source_direction": layer.source_direction,
                "visible_range": [layer.visible_range.0, layer.visible_range.1],
                "bounds": {
                    "x": layer.bounds.x,
                    "y": layer.bounds.y,
                    "width": layer.bounds.width,
                    "height": layer.bounds.height
                }
            })
        })
        .collect()
}

/// Derive the sparse "target movement" frames sampled into keyframes:
/// frame 0 (intro), each animated layer's start/end frame, the intro
/// hold→zoom boundary, every transition-window start, and the outro
/// settle start, plus the final frame. Consumers of the sparse keys must
/// still evaluate per frame (see the module docs "Sparse-keyframe
/// contract") — the sampling only guarantees the curve kinks are present.
fn sparse_target_frames(timeline: &CameraTimeline, total_frames: u64) -> Vec<usize> {
    let mut frames: Vec<usize> = vec![0];
    for (i, &(_, start, end)) in timeline.animated.iter().enumerate() {
        if !frames.contains(&start) {
            frames.push(start);
        }
        if !frames.contains(&end) {
            frames.push(end);
        }
        // Intro hold→zoom boundary of the first animated layer only
        // (later layers have no intro kink): the frame where the intro
        // zoom curve starts (spring kink).
        if start > 0 && i == 0 {
            let still_frames = start.min(
                ((start as f32 * INTRO_DURATION as f32)
                    / (INTRO_DURATION as f32 + INTRO_ZOOM_DURATION as f32))
                    .round() as usize,
            );
            if !frames.contains(&still_frames) {
                frames.push(still_frames);
            }
        }
    }
    // Transition-window starts for every adjacent animated pair.
    let animated = &timeline.animated;
    for i in 0..animated.len().saturating_sub(1) {
        let (_, _, current_end) = &animated[i];
        let next_start = animated[i + 1].1;
        let available_hold = next_start.saturating_sub(*current_end);
        let directed_frames = TRANSITION_FRAME_SPAN
            .saturating_add(TRANSITION_EXTRA_FRAMES)
            .min(TRANSITION_MIN_FRAMES.max(available_hold));
        let trans_start = next_start.saturating_sub(directed_frames);
        // Sample only when the window lies inside the hold between the
        // two layers (a zero hold collapses the window to the handoff,
        // which is already sampled as the layer start/end frame).
        if trans_start < next_start && trans_start >= *current_end && !frames.contains(&trans_start)
        {
            frames.push(trans_start);
        }
    }
    // Outro settle start of the final layer's end.
    if let Some((_, final_end)) = timeline.final_layer_range {
        let outro_start = final_end.saturating_sub(OUTRO_CAMERA_LEAD_FRAMES);
        if outro_start < final_end && !frames.contains(&outro_start) {
            frames.push(outro_start);
        }
    }
    let final_frame = total_frames.saturating_sub(1) as usize;
    if !frames.contains(&final_frame) {
        frames.push(final_frame);
    }
    frames.sort_unstable();
    frames.dedup();
    frames
}

/// Return normalized critically damped motion with no oscillation.
fn spring_progress(progress: f32) -> f32 {
    let clamped = progress.clamp(0.0, 1.0);
    let response = SPRING_RESPONSE;
    let raw = 1.0 - (1.0 + response * clamped) * (-response * clamped).exp();
    let end = 1.0 - (1.0 + response) * (-response).exp();
    (raw / end).clamp(0.0, 1.0)
}

/// Compute blending weights between adjacent animated layers across transitions.
///
/// Returns a `Vec` (not a `HashMap`) so callers iterate in a stable,
/// deterministic order: with a randomly-seeded hasher the weighted f32
/// sums would vary in last bits between runs, breaking byte-level
/// reproducibility of serialized camera manifests.
fn layer_transition_weights(
    timeline: &CameraTimeline,
    frame_index: usize,
    _transition_frames: usize,
) -> Vec<(usize, f32)> {
    let animated = &timeline.animated;
    if animated.is_empty() {
        return Vec::new();
    }
    for i in 0..animated.len().saturating_sub(1) {
        let (curr_idx, _, current_end) = &animated[i];
        let next_idx = animated[i + 1].0;
        let next_start = animated[i + 1].1;
        let trans_end = next_start;
        let available_hold = next_start.saturating_sub(*current_end);
        let directed_frames = TRANSITION_FRAME_SPAN
            .saturating_add(TRANSITION_EXTRA_FRAMES)
            .min(TRANSITION_MIN_FRAMES.max(available_hold));
        let trans_start = next_start.saturating_sub(directed_frames);
        if trans_start <= frame_index && frame_index <= trans_end && trans_end > trans_start {
            let t = (frame_index - trans_start) as f32 / (trans_end - trans_start) as f32;
            let w_next = spring_progress(t);
            let w_curr = 1.0 - w_next;
            return vec![(*curr_idx, w_curr), (next_idx, w_next)];
        }
    }
    for &(idx, start, end) in animated {
        if start <= frame_index && frame_index <= end {
            return vec![(idx, 1.0)];
        }
    }
    for &(idx, start, _end) in animated.iter().rev() {
        if start <= frame_index {
            return vec![(idx, 1.0)];
        }
    }
    vec![(animated[0].0, 1.0)]
}

/// Compute camera target and position for the active frame with smooth transitions.
///
/// Returns a `CameraTransformKeyframe` carrying exactly the four camera
/// properties: position, point-of-interest, orientation, and zoom.
fn compute_frame_camera_state(
    manifest_layers: &[Value],
    layer_images: &LayerImageMap,
    animator_layers: &HashMap<String, Value>,
    frame_index: usize,
    framing: &CameraFramingConfig,
    ease: fn(f32) -> f32,
    timeline: Option<&CameraTimeline>,
) -> CameraTransformKeyframe {
    let scene_size = framing.scene_size;
    let scene_origin = framing.scene_origin;
    let scene_scale = framing.scene_scale;
    let camera_distance = framing.camera_distance;
    let target_center = framing.target_center;
    let output_size = framing.output_size;
    let focal_length = framing.focal_length;
    let timeline = timeline.map_or_else(
        || Cow::Owned(CameraTimeline::from_manifest_layers(manifest_layers)),
        Cow::Borrowed,
    );
    let animated = &timeline.animated;

    if let Some(&(_, first_start, _)) = animated.first()
        && frame_index < first_start
        && first_start > 0
    {
        let still_frames = first_start.min(
            ((first_start as f32 * INTRO_DURATION as f32)
                / (INTRO_DURATION as f32 + INTRO_ZOOM_DURATION as f32))
                .round() as usize,
        );
        let target_cam = compute_frame_camera_state(
            manifest_layers,
            layer_images,
            animator_layers,
            first_start,
            framing,
            ease,
            Some(&timeline),
        );
        let zoom_frames = std::cmp::max(1, first_start.saturating_sub(still_frames));
        let t = if frame_index < still_frames {
            0.0
        } else {
            (frame_index - still_frames) as f32 / zoom_frames as f32
        }
        .clamp(0.0, 1.0);
        let blend = spring_progress(t);
        let cur_x = target_cam.camera_position.x * blend;
        let cur_y = target_cam.camera_position.y * blend;
        let cur_z = camera_distance * (1.0 - blend) + target_cam.camera_position.z * blend;
        let zoom = camera_distance / cur_z.max(1e-6);
        return CameraTransformKeyframe {
            frame_index,
            camera_position: Vector3::new(cur_x, cur_y, cur_z),
            camera_pointofinterest: Vector3::new(cur_x, cur_y, 0.0),
            camera_orientation: Vector3::new(0.0, 0.0, 0.0),
            camera_zoom: zoom.clamp(1e-6, f32::MAX),
        };
    }

    let tracking_frame = frame_index.saturating_sub(CAMERA_FOLLOW_THROUGH_FRAMES);
    let weights = layer_transition_weights(&timeline, tracking_frame, TRANSITION_FRAME_SPAN);
    if weights.is_empty() {
        let zoom = 1.0;
        return CameraTransformKeyframe {
            frame_index,
            camera_position: Vector3::new(0.0, 0.0, camera_distance),
            camera_pointofinterest: Vector3::default(),
            camera_orientation: Vector3::new(0.0, 0.0, 0.0),
            camera_zoom: zoom,
        };
    }

    let final_end_frame = timeline.final_end_frame;
    let mut total_focus_x = 0.0;
    let mut total_focus_y = 0.0;
    let mut total_zoom = 0.0;
    for (idx, weight) in &weights {
        let (fx, fy, zoom) = camera_target_for_layer(
            &manifest_layers[*idx],
            layer_images,
            animator_layers,
            tracking_frame,
            scene_size,
            ease,
            final_end_frame,
        );
        total_focus_x += fx * weight;
        total_focus_y += fy * weight;
        total_zoom += zoom * weight;
    }
    let limited_zoom = total_zoom.clamp(CAMERA_ZOOM_MIN, CAMERA_ZOOM_MAX);
    let cz = camera_distance / limited_zoom;
    let focal_px = (focal_length / SENSOR_HEIGHT_MM) * output_size.1 as f32;

    let dx = total_focus_x - scene_origin.0 as f32 - scene_size.0 as f32 / 2.0;
    let dy = scene_size.1 as f32 / 2.0 - (total_focus_y - scene_origin.1 as f32);

    let anchor_y = (output_size.1 as f32 / 2.0 - target_center.1) / focal_px * camera_distance;
    let anchor_x = (target_center.0 - output_size.0 as f32 / 2.0) / focal_px * camera_distance;

    let layer_world_x = dx * scene_scale + anchor_x;
    let layer_world_y = dy * scene_scale + anchor_y;

    let target_cx = layer_world_x - (target_center.0 - output_size.0 as f32 / 2.0) * cz / focal_px;
    let target_cy = layer_world_y - (output_size.1 as f32 / 2.0 - target_center.1) * cz / focal_px;

    let mut outro_progress: Option<f32> = None;
    if let Some(final_end) = final_end_frame
        && let Some((_, final_range_end)) = timeline.final_layer_range
        && final_range_end >= final_end
    {
        let outro_start = final_end.saturating_sub(OUTRO_CAMERA_LEAD_FRAMES);
        // The pan settle runs on the same lagged frame base as the
        // per-layer outro zoom/drift (`tracking_frame`) so both halves of
        // the outro finish together.
        if tracking_frame > outro_start {
            outro_progress = Some(
                ((tracking_frame - outro_start) as f32 / OUTRO_CAMERA_SETTLE_FRAMES as f32)
                    .clamp(0.0, 1.0),
            );
        }
    }
    let pan_scale = match outro_progress {
        Some(progress) => 1.0 - progress,
        None => 1.0,
    };
    let pan_x = target_cx * pan_scale;
    let pan_y = target_cy * pan_scale;
    let zoom = limited_zoom;

    CameraTransformKeyframe {
        frame_index,
        camera_position: Vector3::new(pan_x, pan_y, cz),
        camera_pointofinterest: Vector3::new(pan_x, pan_y, 0.0),
        camera_orientation: Vector3::new(0.0, 0.0, 0.0),
        camera_zoom: zoom.clamp(1e-6, f32::MAX),
    }
}
