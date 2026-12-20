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

use psd_shared::{
    taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
    taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage},
};
use serde_json::Value;

use crate::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};
use crate::taxonomy_compositor_vo::{CompositedSceneVO, ScreenSpaceTransform};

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
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
    /// Scripting manifest layers with FX clip sidecar markers applied.
    pub tagged_scripting_layers: Vec<Value>,
}

// ── AES402 single-entry-point envelopes ────────────────────────────────────

/// Request verbs the Compositor aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum CompositorOperationVO {
    /// Plan manifests and resolve the run-static scene description.
    PrepareScene,
    /// Stream per-frame scene descriptors.
    IterFrames,
    /// Build a single frame descriptor on demand for lazy streaming.
    BuildFrame,
    /// Register a progress callback.
    SetProgressCallback,
    /// Request cancellation at the next safe boundary.
    Cancel,
    /// Query whether a video is actively processing.
    GetActive,
    /// Query the current pipeline stage.
    GetStage,
}

/// Progress callback: `(progress)` → caller.
pub type ProgressCallback = std::sync::Arc<dyn Fn(&PipelineProgress) + Send + Sync>;

/// One requested Compositor verb and its operands.
#[derive(Clone)]
pub struct CompositorRequestVO {
    /// Verb being requested.
    pub operation: CompositorOperationVO,
    /// PSD source path for `PrepareScene`.
    pub psd_path: Option<PathBuf>,
    /// Run work directory for `PrepareScene`.
    pub work_dir: Option<PathBuf>,
    /// Prepared scene for `IterFrames`.
    pub scene: Option<CompositedSceneVO>,
    /// Shared prepared scene for `BuildFrame` (avoids cloning per frame).
    pub shared_scene: Option<std::sync::Arc<CompositedSceneVO>>,
    /// Frame index for `BuildFrame`.
    pub frame_index: Option<usize>,
    /// Optional background name overriding the config for this run.
    pub background: Option<String>,
    /// EffectCraft transport selection override from the CLI
    /// `--effectcraft-transport` flag (plan `d77e51ff` PR7). When set,
    /// overrides `EFFECTCRAFT_TRANSPORT` env var and the feature-gated
    /// compile-time default; when absent, falls back to
    /// `EFFECTCRAFT_TRANSPORT` then the feature-gated default.
    pub effectcraft_transport: Option<EffectcraftTransportConfig>,
    /// Progress callback for `SetProgressCallback`.
    pub progress_callback: Option<ProgressCallback>,
}

impl std::fmt::Debug for CompositorRequestVO {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CompositorRequestVO")
            .field("operation", &self.operation)
            .field("psd_path", &self.psd_path)
            .field("work_dir", &self.work_dir)
            .field("scene", &self.scene)
            .field("background", &self.background)
            .field("effectcraft_transport", &self.effectcraft_transport)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .finish()
    }
}

impl Default for CompositorRequestVO {
    fn default() -> Self {
        Self {
            operation: CompositorOperationVO::PrepareScene,
            psd_path: None,
            work_dir: None,
            scene: None,
            shared_scene: None,
            frame_index: None,
            background: None,
            effectcraft_transport: None,
            progress_callback: None,
        }
    }
}

impl CompositorRequestVO {
    /// Build a `PrepareScene` request.
    #[must_use]
    pub fn prepare_scene(psd_path: PathBuf, work_dir: PathBuf) -> Self {
        Self {
            operation: CompositorOperationVO::PrepareScene,
            psd_path: Some(psd_path),
            work_dir: Some(work_dir),
            ..Self::default()
        }
    }

    /// Attach an optional background override to a request.
    #[must_use]
    pub fn with_background(mut self, background: impl Into<String>) -> Self {
        self.background = Some(background.into());
        self
    }

    /// Attach an EffectCraft transport selection override to a request.
    #[must_use]
    pub fn with_effectcraft_transport(mut self, config: EffectcraftTransportConfig) -> Self {
        self.effectcraft_transport = Some(config);
        self
    }

    /// Build an `IterFrames` request.
    #[must_use]
    pub fn iter_frames(scene: CompositedSceneVO) -> Self {
        Self {
            operation: CompositorOperationVO::IterFrames,
            scene: Some(scene),
            ..Self::default()
        }
    }

    /// Build a `BuildFrame` request for lazy frame streaming.
    #[must_use]
    pub fn build_frame(scene: std::sync::Arc<CompositedSceneVO>, frame_index: usize) -> Self {
        Self {
            operation: CompositorOperationVO::BuildFrame,
            shared_scene: Some(scene),
            frame_index: Some(frame_index),
            ..Self::default()
        }
    }

    /// Build a `SetProgressCallback` request.
    #[must_use]
    pub fn set_progress_callback(callback: ProgressCallback) -> Self {
        Self {
            operation: CompositorOperationVO::SetProgressCallback,
            progress_callback: Some(callback),
            ..Self::default()
        }
    }

    /// Build a `Cancel` request.
    #[must_use]
    pub fn cancel() -> Self {
        Self {
            operation: CompositorOperationVO::Cancel,
            ..Self::default()
        }
    }

    /// Build a `GetActive` request.
    #[must_use]
    pub fn get_active() -> Self {
        Self {
            operation: CompositorOperationVO::GetActive,
            ..Self::default()
        }
    }

    /// Build a `GetStage` request.
    #[must_use]
    pub fn get_stage() -> Self {
        Self {
            operation: CompositorOperationVO::GetStage,
            ..Self::default()
        }
    }
}

/// Envelope wrapping the concrete value each Compositor verb returns.
#[derive(Debug, Clone)]
pub struct CompositorResponseVO {
    /// Verb that produced this response.
    pub operation: CompositorOperationVO,
    /// Prepared scene for `PrepareScene`.
    pub scene: Option<CompositedSceneVO>,
    /// Generated scene frames for `IterFrames`.
    pub frames: Option<Vec<SceneFrame>>,
    /// Single generated scene frame for `BuildFrame`.
    pub frame: Option<SceneFrame>,
    /// Whether a video is actively processing (`GetActive`).
    pub active: bool,
    /// Current pipeline stage.
    pub stage: PipelineStage,
}

impl CompositorResponseVO {
    /// Construct a response for `operation`.
    #[must_use]
    pub fn new(operation: CompositorOperationVO) -> Self {
        Self {
            operation,
            scene: None,
            frames: None,
            frame: None,
            active: false,
            stage: PipelineStage::Idle,
        }
    }

    /// Attach the prepared scene.
    #[must_use]
    pub fn with_scene(mut self, scene: CompositedSceneVO) -> Self {
        self.scene = Some(scene);
        self
    }

    /// Attach the generated scene frames.
    #[must_use]
    pub fn with_frames(mut self, frames: Vec<SceneFrame>) -> Self {
        self.frames = Some(frames);
        self
    }

    /// Attach the single generated scene frame.
    #[must_use]
    pub fn with_frame(mut self, frame: SceneFrame) -> Self {
        self.frame = Some(frame);
        self
    }

    /// Attach the pipeline stage.
    #[must_use]
    pub fn with_stage(mut self, stage: PipelineStage) -> Self {
        self.stage = stage;
        self
    }

    /// Attach the active flag.
    #[must_use]
    pub fn with_active(mut self, active: bool) -> Self {
        self.active = active;
        self
    }
}
