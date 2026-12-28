//! Consolidated taxonomy value objects for the compositor domain.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_vo.py` — canvas/camera
//! mapping VOs, the scene-scoped camera timeline, the run-static scene
//! description, and the AES402 request/response envelopes.

use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use serde_json::Value;

pub use psd_animator::{
    BrushKeyframeVO, CameraFramingConfig, CameraTimeline, MotionKeyframeVO, ScreenSpaceTransform,
};

// ── Mask reveal (rounded-rectangle capsule brush) VOs ───────────────────────

use psd_shared::taxonomy_common_vo::BrushStrokeVO;
pub use psd_shared::taxonomy_common_vo::SweepAxis;

/// Parsed entry from `brush-manifest.json`.
#[derive(Debug, Clone)]
pub struct BrushLayerManifest {
    /// The geometry exported by Animator, absent in older sidecars.
    pub brush_stroke: Option<BrushStrokeVO>,
    /// Canonical manifest layer id (e.g. `"layer_2"`).
    pub layer_id: String,
    /// Motion keyframes (`frame`, `x`, `y`, `pressure`).
    pub motion_keyframes: Vec<MotionKeyframeVO>,
    /// Brush keyframes (`frame`, `size`, `opacity`).
    pub brush_keyframes: Vec<BrushKeyframeVO>,
}

/// Configuration for rounded-rectangle mask reveal.
#[derive(Debug, Clone, PartialEq)]
pub struct RoundedRectRevealConfig {
    /// Axis along which the capsule grows.
    pub sweep_axis: SweepAxis,
    /// Frame rate of the composition.
    pub fps: f64,
    /// Name of the created shape layer.
    pub shape_name: String,
    /// Roundedness percentage (0..=100); 100 yields a capsule.
    pub roundedness: u8,
    /// `(fit_scale, offset_x, offset_y)` mapping PSD coordinates into the
    /// 1080×1920 EffectCraft composition.
    pub fit_transform: (f64, f64, f64),
    /// Non-zero thickness (in composition pixels) along the axis
    /// perpendicular to `sweep_axis`.
    pub cross_axis_size: f64,
    /// Vertical anchor position for the capsule (in composition coordinates).
    /// For Horizontal sweep, this is the layer's comp-space top edge so the
    /// capsule's top-left corner sits at the design's top-left; for a Vertical
    /// sweep it is unused (the capsule's top edge is at the swept region's min_y).
    pub position_y_anchor: f64,
    /// Horizontal anchor position for the capsule (in composition coordinates).
    /// For Vertical sweep, this is the layer's comp-space left edge so the
    /// capsule's top-left corner sits at the design's top-left; for a Horizontal
    /// sweep it is unused (the capsule's left edge is at the swept region's min_x).
    pub position_x_anchor: f64,
}

impl Default for RoundedRectRevealConfig {
    fn default() -> Self {
        Self {
            sweep_axis: SweepAxis::Horizontal,
            fps: 30.0,
            shape_name: "BrushReveal".to_owned(),
            roundedness: 100,
            fit_transform: (1.0, 0.0, 0.0),
            cross_axis_size: 200.0,
            position_y_anchor: 0.0,
            position_x_anchor: 0.0,
        }
    }
}

impl RoundedRectRevealConfig {
    /// Validate roundedness, frame rate, fit transform, and cross-axis thickness.
    pub fn validate(&self) -> Result<(), String> {
        if self.roundedness > 100 {
            return Err(format!(
                "Roundedness must be between 0 and 100, got {}",
                self.roundedness
            ));
        }
        if !self.fps.is_finite() || self.fps <= 0.0 {
            return Err(format!(
                "Reveal config fps must be finite and positive, got {}",
                self.fps
            ));
        }
        if self.shape_name.trim().is_empty() {
            return Err(format!(
                "Reveal shape layer name must not be empty, got {:?}",
                self.shape_name
            ));
        }
        if !self.cross_axis_size.is_finite() || self.cross_axis_size <= 0.0 {
            return Err(format!(
                "Reveal cross_axis_size must be finite and positive, got {}",
                self.cross_axis_size
            ));
        }
        let (scale, off_x, off_y) = self.fit_transform;
        if !scale.is_finite() || scale <= 0.0 || !off_x.is_finite() || !off_y.is_finite() {
            return Err(format!(
                "Reveal fit_transform must have finite values and positive scale, got ({scale}, {off_x}, {off_y})"
            ));
        }
        Ok(())
    }
}

/// Precomputed keyframe plan for a rounded-rectangle capsule mask reveal.
///
/// The capsule is a **static** shape (no position or rect-size keyframes): it is
/// placed once at the design's corner start point (`static_pos`) at its full
/// `static_size`, and the reveal is driven entirely by keyframed
/// `transform/scale` (`scale_keys`). For a horizontal sweep `scale.x` grows
/// 0 → 100 while `scale.y` stays 100; for a vertical sweep the axes are
/// transposed.
#[derive(Debug, Clone, PartialEq)]
pub struct MaskRevealPlan {
    /// Static position `[x, y]` of the shape layer's top-left corner in composition
    /// space (the design's corner start point). Not keyframed.
    pub static_pos: [f64; 2],
    /// Static `[width, height]` of the full capsule at 100% scale (the total
    /// sweep extent × cross-axis thickness). Not keyframed.
    pub static_size: [f64; 2],
    /// Timed `transform/scale` keyframes `(time_sec, [scale_x, scale_y, 100.0])`.
    /// The sweep axis grows 0 → 100; the cross axis stays 100.
    pub scale_keys: Vec<(f64, [f64; 3])>,
}

// ── CanvasRect ───────────────────────────────────────────────────────────────

/// Axis-aligned rectangle in canvas coordinates.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CanvasRect {
    /// Left edge.
    pub left: f32,
    /// Top edge.
    pub top: f32,
    /// Right edge.
    pub right: f32,
    /// Bottom edge.
    pub bottom: f32,
}

impl CanvasRect {
    /// Construct from edges.
    #[must_use]
    pub const fn new(left: f32, top: f32, right: f32, bottom: f32) -> Self {
        Self {
            left,
            top,
            right,
            bottom,
        }
    }

    /// Width (`right - left`).
    #[must_use]
    pub fn width(&self) -> f32 {
        self.right - self.left
    }

    /// Height (`bottom - top`).
    #[must_use]
    pub fn height(&self) -> f32 {
        self.bottom - self.top
    }
}

/// EffectCraft layer or camera id value object.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
pub struct LayerId {
    /// Opaque EffectCraft id.
    pub value: String,
}

impl LayerId {
    /// Construct a `LayerId`.
    #[must_use]
    pub const fn new(value: String) -> Self {
        Self { value }
    }
}

/// Human-readable layer name value object.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
pub struct LayerName {
    /// Raw layer name.
    pub value: String,
}

impl LayerName {
    /// Construct a layer name (empty / whitespace names become `"Unnamed"`).
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        let value: String = value.into();
        if value.trim().is_empty() {
            Self {
                value: "Unnamed".to_owned(),
            }
        } else {
            Self { value }
        }
    }

    /// Strip null-suffixed PSD layer names to their display form.
    #[must_use]
    pub fn clean(raw: &str) -> String {
        raw.split('\0').next().unwrap_or_default().to_owned()
    }

    /// The name whitespace-trimmed; the row owns the display cut.
    #[must_use]
    pub fn display_name(&self) -> String {
        self.value.trim().to_owned()
    }
}

// ── Visual & UI VOs ─────────────────────────────────────────────────────────

/// Immutable run-static scene description produced by `prepare_scene`.
///
/// The EffectCraft pipeline owns all per-frame rendering: `prepare_scene`
/// writes the `.ecproj` to disk and downstream consumers read it back, so
/// this VO only carries the run-static paths and timing the renderer needs.
#[derive(Debug, Clone, PartialEq)]
pub struct CompositedSceneVO {
    /// Validated absolute PSD source path.
    pub source_path: PathBuf,
    /// Work directory this run reserved (holds `.ecproj` and manifests).
    pub work_dir: PathBuf,
    /// EffectCraft project path produced during preparation.
    pub ecproj_path: PathBuf,
    /// Scripting manifest path.
    pub scripting_manifest_path: PathBuf,
    /// Total frames in the run.
    pub total_frames: u32,
    /// Frames per second.
    pub fps: f32,
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Document rect in float canvas units.
    pub doc_canvas_rect: CanvasRect,
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
}

impl CompositedSceneVO {
    /// Validate timeline and output invariants for one composited scene.
    pub fn validate(&self) -> Result<(), String> {
        if self.output_size.0 == 0 || self.output_size.1 == 0 {
            return Err("Composited scene output size must be positive".to_owned());
        }
        if self.total_frames == 0 {
            return Err("Composited scene requires a positive frame count".to_owned());
        }
        if self.fps <= 0.0 {
            return Err("Composited scene requires a positive frame rate".to_owned());
        }
        Ok(())
    }
}

/// Path-string helper used by the planner VO (avoids `str(Path)` in the agent).
pub fn path_to_string(path: &Path) -> String {
    path.to_string_lossy().into_owned()
}

/// Parameters for building the composited scene VO.
pub struct BuildSceneVoParams {
    /// Validated absolute PSD source path.
    pub source_path: PathBuf,
    /// Work directory this run reserved (holds `.ecproj` and manifests).
    pub work_dir: PathBuf,
    /// EffectCraft project path produced during preparation.
    pub ecproj_path: PathBuf,
    /// Scripting manifest path.
    pub scripting_manifest_path: PathBuf,
    /// Total frames in the run.
    pub total_frames: u32,
    /// Frames per second.
    pub fps: f32,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<serde_json::Value>,
}

/// Parameters for one persistent-session preparation run.
pub struct SessionPreparationParams<'a> {
    /// Path to the `.ecproj` to persist at the end.
    pub ecproj_path: &'a Path,
    /// Canonicalized PSD source path.
    pub source_path: &'a Path,
    /// Frames per second.
    pub fps_f64: f64,
    /// Total composition duration in seconds.
    pub duration_sec: f64,
    /// Total frame count (used to default a missing `visible_range` end
    /// to the last frame, mirroring the McpStdio timeline path).
    pub total_frames: u64,
    /// Scripting manifest layer entries.
    pub manifest_layers: &'a [serde_json::Value],
    /// PSD document canvas size in pixels, if the scripting manifest
    /// carries one. Used as the fit-transform fallback when the imported
    /// composition exposes no width/height (the Fake transport, or a
    /// real comp whose metadata is not surfaced by `info`): the drive
    /// loop then fits the *document* canvas into 1080×1920 instead of
    /// assuming identity.
    pub manifest_canvas: Option<(f64, f64)>,
    /// Camera manifest path.
    pub camera_manifest_path: &'a Path,
    /// Brush manifest path.
    pub brush_manifest_path: &'a Path,
    /// Drag manifest path.
    pub drag_manifest_path: &'a Path,
}

/// Parameters for constructing the CompositorCapability.
pub struct CompositorCapabilityParams {
    /// Upstream scripting aggregate.
    pub scripting:
        std::sync::Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
    /// Upstream animator aggregate.
    pub animator: std::sync::Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
    /// EffectCraft composition setup protocol.
    pub ec_setup: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftSetupProtocol,
    >,
    /// EffectCraft media importer protocol.
    pub ec_importer: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol,
    >,
    /// EffectCraft timeline protocol.
    pub ec_timeline: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol,
    >,
    /// EffectCraft camera protocol.
    pub ec_camera: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol,
    >,
    /// EffectCraft brush keyframe protocol.
    pub ec_brush: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftBrushKeyframeProtocol,
    >,
    /// EffectCraft drag keyframe protocol.
    pub ec_drag: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftDragKeyframeProtocol,
    >,
    /// EffectCraft mask reveal protocol.
    pub ec_mask_reveal: std::sync::Arc<
        dyn crate::contract_compositor_protocol::ICompositorEffectcraftMaskRevealProtocol,
    >,
}

/// Planned EffectCraft keyframe operation for the shared brush overlay layer.
#[derive(Debug, Clone, PartialEq)]
pub enum BrushKeyframeOp {
    /// Scalar property keyframe (`transform/opacity`).
    Scalar {
        /// Property path relative to the layer.
        path: &'static str,
        /// Keyframe time in seconds.
        time_sec: f64,
        /// Scalar value.
        value: f64,
    },
    /// 3-component vector property keyframe (`transform/position`, `transform/scale`).
    Vec3 {
        /// Property path relative to the layer.
        path: &'static str,
        /// Keyframe time in seconds.
        time_sec: f64,
        /// Vector value `[x, y, z]`.
        value: [f64; 3],
    },
}

/// Explicit EffectCraft layer target: numeric layer ID or literal layer name.
///
/// Separates numeric EffectCraft layer IDs from layer names at the API
/// boundary so literal numeric layer names (such as `"007"` or `"2026"`) are
/// never coerced into numeric JSON IDs.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LayerTarget<'a> {
    /// Numeric EffectCraft layer ID.
    Id(u64),
    /// Literal layer name.
    Name(&'a str),
}

impl LayerTarget<'_> {
    /// Convert this target to its JSON representation for EffectCraft `--params`.
    #[must_use]
    pub fn to_json_value(self) -> serde_json::Value {
        match self {
            Self::Id(id) => serde_json::Value::from(id),
            Self::Name(name) => serde_json::Value::from(name),
        }
    }
}

/// Parsed drag keyframe entry from `drag-manifest.json`.
#[derive(Debug, Clone, Copy)]
pub struct ParsedDragKeyframe {
    /// Animation frame index.
    pub frame: u64,
    /// Horizontal canvas coordinate.
    pub x: f64,
    /// Vertical canvas coordinate.
    pub y: f64,
}

/// Parsed drag layer entry from `drag-manifest.json`.
#[derive(Debug, Clone)]
pub struct ParsedDragLayer {
    /// Source layer identifier.
    pub layer_id: String,
    /// Ordered drag keyframes for the layer.
    pub drag_keyframes: Vec<ParsedDragKeyframe>,
}

// ── Run-preparation VOs (moved from the legacy preparation module) ─────────

use std::collections::HashMap;

/// Paths one preparation run reserves for itself under its work directory.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CompositorRunPathsVO {
    /// Validated absolute PSD source path.
    pub source_path: PathBuf,
    /// Run work directory.
    pub work_dir: PathBuf,
    /// Path the Scripting manifest is written to.
    pub scripting_manifest_path: PathBuf,
}

/// Layer payloads of both generated manifests and the declared timeline.
///
/// `declared_total_frames` and `declared_fps` are the animator manifest's own
/// numbers, coerced while reading so the timing check has primitives to judge
/// rather than an unvalidated JSON member.
#[derive(Debug, Clone, PartialEq)]
pub struct CompositorManifestsVO {
    /// Scripting manifest layers.
    pub scripting_layers: Vec<Value>,
    /// Animator layer payloads keyed by layer id.
    pub animator_layers: HashMap<String, Value>,
    /// Declared total frames from the scripting manifest.
    pub declared_total_frames: u32,
    /// Declared FPS from the scripting manifest.
    pub declared_fps: f32,
}

/// Validated timeline of one run, read from the scripting manifest.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CompositorTimingVO {
    /// Total frames in the run.
    pub total_frames: u32,
    /// Frames per second.
    pub fps: f32,
}

// ── EffectCraft keyframe helpers ────────────────────────────────────────────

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
    ) -> Result<Vec<ParsedDragLayer>, crate::taxonomy_compositor_error::CompositorDomainError> {
        use crate::taxonomy_compositor_error::CompositorDomainError;
        let content = std::fs::read_to_string(path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read drag manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid drag manifest JSON: {e}"))
        })?;
        // Simplified shape: `drag_layers` is an object keyed by layer
        // name; each entry carries `layer_id` and a `keyframes` array.
        let drag_layers = value.get("drag_layers").ok_or_else(|| {
            CompositorDomainError::Validation("drag_layers object not found".to_owned())
        })?;
        let drag_map = drag_layers.as_object().ok_or_else(|| {
            CompositorDomainError::Validation("drag_layers must be an object".to_owned())
        })?;
        let mut parsed = Vec::with_capacity(drag_map.len());
        for layer in drag_map.values() {
            let layer_id = layer
                .get("layer_id")
                .and_then(|v| v.as_str())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("drag layer missing layer_id".to_owned())
                })?
                .to_owned();
            let keyframes_arr = layer
                .get("keyframes")
                .and_then(|v| v.as_array())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("keyframes array not found".to_owned())
                })?;
            let drag_keyframes = keyframes_arr
                .iter()
                .map(|kf| {
                    let frame = kf.get("frame").and_then(|v| v.as_u64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe frame".to_owned())
                    })?;
                    let position = kf.get("position").ok_or_else(|| {
                        CompositorDomainError::Validation(
                            "drag keyframe missing position".to_owned(),
                        )
                    })?;
                    let x = position.get("x").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe x".to_owned())
                    })?;
                    let y = position.get("y").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe y".to_owned())
                    })?;
                    Ok(ParsedDragKeyframe { frame, x, y })
                })
                .collect::<Result<Vec<_>, CompositorDomainError>>()?;
            parsed.push(ParsedDragLayer {
                layer_id,
                drag_keyframes,
            });
        }
        Ok(parsed)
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
    ) -> Result<Vec<BrushLayerManifest>, crate::taxonomy_compositor_error::CompositorDomainError>
    {
        use crate::taxonomy_compositor_error::CompositorDomainError;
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
    ///
    /// Simplified shape: `brush_layers` is an object keyed by layer name;
    /// each entry carries `layer_id` and a `keyframes` array of
    /// `{frame, opacity, scale, position:{x,y,z}}`.
    pub fn parse_brush_manifest_value(
        value: &Value,
    ) -> Result<Vec<BrushLayerManifest>, crate::taxonomy_compositor_error::CompositorDomainError>
    {
        use crate::taxonomy_compositor_error::CompositorDomainError;
        let layers = value.get("brush_layers").ok_or_else(|| {
            CompositorDomainError::Validation("brush_layers object not found".to_owned())
        })?;
        let layer_map = layers.as_object().ok_or_else(|| {
            CompositorDomainError::Validation("brush_layers must be an object".to_owned())
        })?;
        let mut parsed = Vec::with_capacity(layer_map.len());
        for layer in layer_map.values() {
            let layer_id = layer
                .get("layer_id")
                .and_then(|v| v.as_str())
                .unwrap_or_default()
                .to_owned();
            let Some(keyframes) = layer.get("keyframes").and_then(|v| v.as_array()) else {
                tracing::warn!("Skipping brush_layers layer {layer_id}: keyframes is not an array");
                continue;
            };
            let motion_kfs = keyframes
                .iter()
                .enumerate()
                .filter_map(|(kf_idx, kf)| {
                    let position = kf.get("position");
                    let frame = kf.get("frame").and_then(|v| v.as_i64());
                    let x = position
                        .and_then(|p| p.get("x"))
                        .and_then(|v| v.as_f64());
                    let y = position
                        .and_then(|p| p.get("y"))
                        .and_then(|v| v.as_f64());
                    let (Some(frame), Some(x), Some(y)) = (frame, x, y) else {
                        tracing::warn!(
                            "Skipping layer {layer_id} keyframes[{kf_idx}]: missing or invalid frame/position.x/position.y"
                        );
                        return None;
                    };
                    let opacity = Self::parse_unit_opacity(
                        kf,
                        &format!("layer {layer_id} keyframes[{kf_idx}]"),
                    );
                    Some(MotionKeyframeVO::new(frame, x, y, opacity))
                })
                .collect();
            let brush_stroke = layer
                .get("brush_stroke")
                .map(|value| {
                    serde_json::from_value::<BrushStrokeVO>(value.clone())
                        .map_err(|err| {
                            CompositorDomainError::Validation(format!(
                                "Invalid brush geometry for {layer_id}: {err}"
                            ))
                        })
                        .and_then(|stroke| {
                            if stroke.diameter_psd.is_finite() && stroke.diameter_psd > 0.0 {
                                Ok(stroke)
                            } else {
                                Err(CompositorDomainError::Validation(format!(
                                    "Invalid brush diameter for {layer_id}"
                                )))
                            }
                        })
                })
                .transpose()?;
            parsed.push(BrushLayerManifest {
                brush_stroke,
                layer_id,
                motion_keyframes: motion_kfs,
                brush_keyframes: Vec::new(),
            });
        }
        Ok(parsed)
    }
}
