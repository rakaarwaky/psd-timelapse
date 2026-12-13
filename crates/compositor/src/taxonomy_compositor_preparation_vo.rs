//! Value objects carried across the compositor run-preparation boundary.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_preparation_vo.py`.
//! `prepare_scene` plans two manifests, resolves the static scene geometry and
//! assembles the run-static scene. These carriers move those products between
//! the agent, which owns the sequence, and the planning and layout
//! capabilities, which own the work, so no primitive tuple crosses a contract
//! signature.

use std::collections::HashMap;
use std::path::PathBuf;

use serde_json::Value;

use crate::taxonomy_compositor_scene_vo::SceneLayer;
use crate::taxonomy_compositor_vo::{CanvasMapping, ScreenSpaceTransform};

/// One run keeps every generated scene texture under this work-directory folder.
pub const SCENE_TEXTURE_DIR: &str = "scene-textures";

/// Paths one preparation run reserves for itself under its work directory.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CompositorRunPathsVO {
    /// Validated absolute PSD source path.
    pub source_path: PathBuf,
    /// Run work directory.
    pub work_dir: PathBuf,
    /// Directory under `work_dir` for generated scene textures.
    pub scene_tex_dir: PathBuf,
    /// Path the Scripting manifest is written to.
    pub scripting_manifest_path: PathBuf,
    /// Path the Animator manifest is written to.
    pub animator_manifest_path: PathBuf,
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
    /// Animator manifest layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Declared total frames from the animator manifest.
    pub declared_total_frames: u32,
    /// Declared FPS from the animator manifest.
    pub declared_fps: f32,
}

/// Validated timeline of one run, read from the animator manifest.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CompositorTimingVO {
    /// Total frames in the run.
    pub total_frames: u32,
    /// Frames per second.
    pub fps: f32,
}

/// Resolved scene geometry, mappings, and plane set for one run.
#[derive(Debug, Clone, PartialEq)]
pub struct SceneLayoutVO {
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: crate::taxonomy_design_mockup_vo::LayerImageMap,
    /// Document canvas size in pixels.
    pub canvas_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Base design mockup planes.
    pub design_mockup_layers: Vec<SceneLayer>,
    /// Runtime document rectangle `(left, top, right, bottom)`.
    pub runtime_document_rect: (u32, u32, u32, u32),
    /// Shared frame mapping.
    pub frame_mapping: CanvasMapping,
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
}
