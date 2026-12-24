//! Consolidated taxonomy value objects for the compositor domain.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_vo.py` — canvas/camera
//! mapping VOs, the scene-scoped camera timeline, the run-static scene
//! description, the AES402 request/response envelopes, and `InteractionSpriteVO`
//! (re-homed here from the renderer's taxonomy per §5 step 4 so `compositor`
//! carries zero `render` imports; `render` re-homes the same type into its own
//! taxonomy for its surface layer).

use std::collections::HashMap;
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::taxonomy_compositor_scene_vo::{CameraState, SceneLayer};

/// An RGBA colour fixture (`tuple[int, int, int, int]`).
pub type ColorTuple = [u8; 4];

/// Strip null-suffixed PSD layer names to their display form.
pub fn clean_layer_name(raw: &str) -> String {
    LayerName::clean(raw)
}

/// Re-export `Rect2D` for callers that need the shared VO shape.
pub use psd_shared::taxonomy_common_vo::Rect2D as _Rect2DReexport;

pub use psd_animator::{
    BrushKeyframeVO, CameraFramingConfig, CameraKeyframe, CameraMotion, CameraTimeline,
    MotionKeyframeVO, ScreenSpaceTransform,
};

// ── Mask reveal (rounded-rectangle capsule brush) VOs ───────────────────────

/// Axis along which a brush mask reveal sweeps.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub enum SweepAxis {
    /// Sweep along the X axis (grow `width`).
    #[default]
    Horizontal,
    /// Sweep along the Y axis (grow `height`).
    Vertical,
}

/// Parsed entry from `brush-manifest.json`.
#[derive(Debug)]
pub struct BrushLayerManifest {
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

// ── CanvasMapping ────────────────────────────────────────────────────────────

/// Canvas coordinate mapping from source scene bounds to output canvas.
///
/// Mirrors `modules/compositor/src/taxonomy_compositor_vo.py` `CanvasMapping`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CanvasMapping {
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Scene size in pixels.
    pub scene_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Document canvas rectangle.
    pub document_rect: Option<(u32, u32, u32, u32)>,
    /// Scene-to-output scale factor.
    pub scene_fit_scale: f32,
}

impl CanvasMapping {
    /// Construct a mapping from source and target dimensions.
    pub fn from_scene_bounds(
        output_size: (u32, u32),
        scene_size: (u32, u32),
        scene_origin: (u32, u32),
        document_rect: Option<(u32, u32, u32, u32)>,
    ) -> Self {
        let scene_fit_scale = if output_size.0 > 0 && scene_size.0 > 0 {
            output_size.0 as f32 / scene_size.0 as f32
        } else {
            1.0
        };
        Self {
            output_size,
            scene_size,
            scene_origin,
            document_rect,
            scene_fit_scale,
        }
    }
}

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

/// One extracted root layer: stable id, pixels, visibility, and display name.
///
/// The extraction map values a raw image alongside its stable `layer_id` and
/// visibility flag so consumers can resolve by the Scripting manifest id and
/// skip hidden layers instead of failing.
#[derive(Debug, Clone, PartialEq)]
pub struct RootLayerRecord {
    /// Stable Scripting manifest id.
    pub layer_id: String,
    /// Bounding box `(left, top, right, bottom)`.
    pub bbox: (u32, u32, u32, u32),
    /// Decoded RGBA pixels.
    pub image: image::RgbaImage,
    /// Whether the source layer is visible.
    pub is_visible: bool,
    /// Display name.
    pub display_name: String,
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

/// Run-static context for rendering cursor/brush interaction overlays.
#[derive(Debug, Clone)]
pub struct InteractionFrameContext {
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Scene native size in pixels.
    pub scene_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Document rectangle `(left, top, right, bottom)`.
    pub document_rect: (u32, u32, u32, u32),
    /// Directory holding the generated textures.
    pub texture_dir: PathBuf,
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: crate::taxonomy_design_mockup_vo::LayerImageMap,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Native-scene to output transform, when resolved.
    pub screen_transform: Option<ScreenSpaceTransform>,
    /// Camera state, when the live per-frame planes are available.
    pub camera_state: Option<CameraState>,
    /// Live per-frame design planes by layer id; required together with
    /// `camera_state` so cursor/brush anchors project through the same camera.
    pub frame_planes: Option<HashMap<String, SceneLayer>>,
}

/// Two small interaction sprites: cursor arrow + brush ring (§5 step 4).
///
/// Re-homed here from `modules/renderer/src/taxonomy_renderer_vo.py:240` so
/// `compositor` carries zero `render` imports. Each sprite is a small opaque
/// image positioned in output-frame pixel coordinates. The GPU rasterizer draws
/// them as two small quads at the projected position; the CPU software
/// rasterizer composites them onto the canvas in memory.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct InteractionSpriteVO {
    /// Cursor arrow sprite (96×96), when a cursor is visible.
    pub cursor_image: Option<image::RgbaImage>,
    /// Cursor sprite centre in output pixels.
    pub cursor_position: (f32, f32),
    /// Brush ring sprite, when a brush is active.
    pub brush_image: Option<image::RgbaImage>,
    /// Brush ring centre in output pixels.
    pub brush_position: (f32, f32),
    /// Brush ring radius in pixels.
    pub brush_radius: f32,
}

impl InteractionSpriteVO {
    /// Empty sprite set (no cursor, no brush).
    #[must_use]
    pub const fn empty() -> Self {
        Self {
            cursor_image: None,
            cursor_position: (0.0, 0.0),
            brush_image: None,
            brush_position: (0.0, 0.0),
            brush_radius: 0.0,
        }
    }

    /// Whether either sprite is present.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cursor_image.is_none() && self.brush_image.is_none()
    }
}

/// Immutable run-static scene description produced by `prepare_scene`.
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
    /// Directory holding generated scene textures.
    pub scene_tex_dir: PathBuf,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: crate::taxonomy_design_mockup_vo::LayerImageMap,
    /// Document canvas size in pixels.
    pub canvas_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Base design mockup planes.
    pub design_mockup_layers: Vec<SceneLayer>,
    /// Background plane composited behind everything.
    pub background_plane: SceneLayer,
    /// Document canvas plane.
    pub canvas_plane: SceneLayer,
    /// Runtime document rectangle `(left, top, right, bottom)`.
    pub runtime_document_rect: (u32, u32, u32, u32),
    /// Document rect in float canvas units.
    pub doc_canvas_rect: CanvasRect,
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
    /// Camera distance used for the scene.
    pub camera_distance: f32,
    /// Scene-fit scale into the document rectangle.
    pub scene_fit_scale: f32,
    /// UI world scale at the reference plane.
    pub ui_scale: f32,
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

pub use crate::taxonomy_compositor_preparation_vo::{
    CompositorOperationVO, CompositorRequestVO, CompositorResponseVO, ProgressCallback,
};

/// Path-string helper used by the planner VO (avoids `str(Path)` in the agent).
pub fn path_to_string(path: &Path) -> String {
    path.to_string_lossy().into_owned()
}

/// Extracted root layer bounding box and record pair.
pub type RootLayerEntry = ((u32, u32, u32, u32), RootLayerRecord);

/// Extracted root layer records keyed by manifest id.
pub type RootLayerRecordMap = HashMap<String, RootLayerEntry>;

/// Borrowed silhouette bounding box and image slice.
pub type SilhouetteLayerRef<'a> = ((u32, u32, u32, u32), &'a image::RgbaImage);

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
    /// Directory holding generated scene textures.
    pub scene_tex_dir: PathBuf,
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
    /// to the last frame, mirroring the Subprocess timeline path).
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
