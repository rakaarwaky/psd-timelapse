//! Compositor response payloads.
//!
//! `CompositorResponseVO` wraps the concrete value each Compositor verb
//! returns; it carries the prepared scene (for `PrepareScene`), the active
//! flag (for `GetActive`), and the pipeline stage (for `GetStage`).

use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

use crate::taxonomy_compositor_request::CompositorOperationVO;
use crate::taxonomy_compositor_vo::CompositedSceneVO;

/// Envelope wrapping the concrete value each Compositor verb returns.
#[derive(Debug, Clone)]
pub struct CompositorResponseVO {
    /// Verb that produced this response.
    pub operation: CompositorOperationVO,
    /// Prepared scene for `PrepareScene`.
    pub scene: Option<CompositedSceneVO>,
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

/// Extract the prepared scene from a `PrepareScene` response.
/// Returns an empty scene if a different verb was served.
#[must_use]
pub fn into_scene(response: &CompositorResponseVO) -> CompositedSceneVO {
    match &response.scene {
        Some(scene) => scene.clone(),
        None => CompositedSceneVO {
            source_path: std::path::PathBuf::new(),
            work_dir: std::path::PathBuf::new(),
            ecproj_path: std::path::PathBuf::new(),
            scripting_manifest_path: std::path::PathBuf::new(),
            total_frames: 0,
            fps: 0.0,
            output_size: (0, 0),
            manifest_layers: Vec::new(),
            doc_canvas_rect: Default::default(),
            screen_transform: Default::default(),
        },
    }
}

/// Extract the pipeline stage from a `GetStage` response.
/// Returns `Idle` if a different verb was served.
#[must_use]
pub fn into_stage(response: &CompositorResponseVO) -> PipelineStage {
    response.stage
}

/// Extract the active flag from a `GetActive` response.
/// Returns `false` if a different verb was served.
#[must_use]
pub fn into_active(response: &CompositorResponseVO) -> bool {
    match response.operation {
        CompositorOperationVO::GetActive => response.active,
        _ => false,
    }
}
