//! Value objects describing Design Mockup frame rendering requests.
//!
//! Mirrors `modules/compositor/src/taxonomy_design_mockup_vo.py`.

use std::collections::HashMap;
use std::path::{Path, PathBuf};

use serde_json::Value;

use crate::taxonomy_compositor_cache_vo::as_float;
use crate::taxonomy_compositor_scene_vo::CameraState;
use crate::taxonomy_compositor_vo::{CanvasMapping, ScreenSpaceTransform};

/// Axis-aligned rectangle `(left, top, right, bottom)`.
pub type FloatRect = (f32, f32, f32, f32);

/// Stateful builder inputs for one Photoshop workspace chrome frame.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct PhotoshopChromeLayout {
    /// Full output frame size in pixels.
    pub output_size: (u32, u32),
    /// Menu bar rectangle.
    pub menu_bar: FloatRect,
    /// Options bar rectangle.
    pub options_bar: FloatRect,
    /// Toolbar rectangle.
    pub toolbar: FloatRect,
    /// Layers panel rectangle.
    pub layers_panel: FloatRect,
    /// Document viewport rectangle.
    pub document_viewport: FloatRect,
}

/// One Layers-panel row: geometry plus a swatch colour per manifest layer.
#[derive(Debug, Clone, PartialEq)]
pub struct PhotoshopLayerRow {
    /// Row rectangle `(left, top, right, bottom)`.
    pub rect: FloatRect,
    /// Layer display name shown in the row.
    pub display_name: String,
    /// Thumbnail swatch colour (RGBA).
    pub swatch: [u8; 4],
    /// Whether the row renders the eye (visible) glyph.
    pub visible: bool,
}

/// Scene canvas dimensions and origin derived from extracted layer bounds.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct SceneSpaceVO {
    /// Scene `(width, height)` in pixels.
    pub size: (u32, u32),
    /// Scene `(origin_x, origin_y)` in pixels.
    pub origin: (u32, u32),
}

/// One layer's validated motion keyframes with pre-extracted frame numbers.
///
/// The capability validates each immutable sequence once per scene instead of
/// re-validating and re-scanning it for every layer and every frame. `frames`
/// mirrors `select_keyframe_at_frame`'s frame-number reading so selection
/// semantics — including non-numeric frames counting as 0 — are identical to
/// the legacy scan; `ordered` records whether those frame numbers are
/// non-decreasing.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct MotionKeyframeIndex {
    /// The validated keyframe mappings.
    pub keyframes: Vec<Value>,
    /// Pre-extracted frame numbers, aligned with `keyframes`.
    pub frames: Vec<u32>,
    /// Whether `frames` is non-decreasing.
    pub ordered: bool,
}

/// Empty keyframe index used when an animator layer carries no keyframes.
pub static EMPTY_KEYFRAME_INDEX: MotionKeyframeIndex = MotionKeyframeIndex {
    keyframes: Vec::new(),
    frames: Vec::new(),
    ordered: false,
};

/// Validate one animator layer's motion keyframes once, eagerly.
///
/// # Errors
///
/// Returns `Err` when `motion_keyframes` is not a sequence of objects.
pub fn validated_motion_keyframe_index(
    animator_layer: &Value,
) -> Result<MotionKeyframeIndex, String> {
    let raw_keyframes = animator_layer
        .get("motion_keyframes")
        .ok_or("animator layer must carry motion_keyframes")?;
    let arr = raw_keyframes
        .as_array()
        .ok_or("Animator motion_keyframes must be a sequence")?;
    let mut keyframes: Vec<Value> = Vec::with_capacity(arr.len());
    let mut frames: Vec<u32> = Vec::with_capacity(arr.len());
    for raw_keyframe in arr {
        let object = raw_keyframe
            .as_object()
            .ok_or("Animator keyframe must be a mapping")?;
        let _ = object;
        let frame = as_float(raw_keyframe.get("frame"), 0.0) as u32;
        keyframes.push(raw_keyframe.clone());
        frames.push(frame);
    }
    let ordered = frames.windows(2).all(|w| w[0] <= w[1]);
    Ok(MotionKeyframeIndex {
        keyframes,
        frames,
        ordered,
    })
}

/// Select the latest indexed keyframe at or before `frame_index`.
///
/// Returns `None` when the index is empty or the frame precedes the first
/// keyframe. When the index is unordered, falls back to the legacy linear scan
/// (identical semantics).
#[must_use]
pub fn keyframe_from_index(index: &MotionKeyframeIndex, frame_index: usize) -> Option<&Value> {
    if index.keyframes.is_empty() {
        return None;
    }
    if index.ordered {
        // Upper-bound insertion position (the first frame > frame_index).
        let position = index
            .frames
            .partition_point(|f| (*f as usize) <= frame_index);
        if position == 0 {
            return None;
        }
        return index.keyframes.get(position - 1);
    }
    let mut selected: Option<&Value> = None;
    for (keyframe, frame) in index.keyframes.iter().zip(index.frames.iter()) {
        if *frame as usize <= frame_index {
            selected = Some(keyframe);
        } else {
            break;
        }
    }
    selected
}

/// Layer-image lookup shape: layer id → (bbox, shared pixel data).
///
/// The bbox is `(left, top, right, bottom)` in the extracted document space;
/// the payload is an `Arc` to the raster image to avoid cloning per frame.
pub type LayerImageMap = HashMap<String, ((u32, u32, u32, u32), std::sync::Arc<image::RgbaImage>)>;

/// Immutable input bundle required to render one Design Mockup frame.
#[derive(Debug, Clone)]
pub struct DesignMockupFrameRequest {
    /// Ordered base scene planes.
    pub base_layers: Vec<crate::taxonomy_compositor_scene_vo::SceneLayer>,
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: LayerImageMap,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Zero-based frame index being rendered.
    pub frame_index: u32,
    /// Canvas (document) size in pixels.
    pub canvas_size: (u32, u32),
    /// Directory holding generated texture files.
    pub texture_dir: PathBuf,
    /// Scene-space origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
    /// Camera state for this frame.
    pub camera_state: CameraState,
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Shared canvas mapping for this run.
    pub mapping: CanvasMapping,
}

/// Return the extracted-file path for one layer id inside `texture_dir`.
///
/// The naming rule the scene assembly uses for per-frame plane textures; kept
/// here so `design_mockup` and `scene_assembly` share one source of truth.
#[must_use]
pub fn texture_path_for(texture_dir: &Path, layer_id: &str) -> PathBuf {
    texture_dir.join(format!("{layer_id}.png"))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn animator_layer() -> Value {
        serde_json::json!({
            "motion_keyframes": [
                {"frame": 0, "x": 10.0, "y": 20.0},
                {"frame": 5, "x": 50.0, "y": 60.0},
                {"frame": 10, "x": 90.0, "y": 100.0}
            ]
        })
    }

    #[test]
    fn validated_motion_keyframe_index_ordered() {
        let index = validated_motion_keyframe_index(&animator_layer()).unwrap();
        assert_eq!(index.frames, vec![0, 5, 10]);
        assert!(index.ordered);
    }

    #[test]
    fn keyframe_from_index_selects_latest_at_or_before() {
        let index = validated_motion_keyframe_index(&animator_layer()).unwrap();
        let key = keyframe_from_index(&index, 7).unwrap();
        assert_eq!(key["x"], 50.0);
        assert_eq!(keyframe_from_index(&index, 0).unwrap()["x"], 10.0);
        assert_eq!(keyframe_from_index(&index, 11).unwrap()["x"], 90.0);
        assert!(keyframe_from_index(&index, 0usize).is_some());
    }

    #[test]
    fn keyframe_from_index_returns_none_before_first() {
        let index = MotionKeyframeIndex::default();
        assert!(keyframe_from_index(&index, 0).is_none());
        let index = MotionKeyframeIndex {
            frames: vec![5],
            keyframes: vec![serde_json::json!({"x": 1.0})],
            ordered: true,
        };
        assert!(keyframe_from_index(&index, 4).is_none());
        assert_eq!(keyframe_from_index(&index, 5).unwrap()["x"], 1.0);
    }

    #[test]
    fn texture_path_uses_layer_id() {
        assert_eq!(
            texture_path_for(Path::new("/tmp/tex"), "layer_3"),
            PathBuf::from("/tmp/tex/layer_3.png")
        );
    }
}
