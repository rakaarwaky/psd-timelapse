//! `psd-compositor` — Request payloads for the Compositor feature.
//!
//! AES707: request enums carry VO payload fields in their variants and
//! expose a named constructor per verb so callers never build the enum by hand.

use std::fmt;

use psd_shared::taxonomy_common_vo::Rect2D;
use psd_shared::taxonomy_path_vo::FilePath;

use crate::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};
use crate::taxonomy_compositor_vo::{CompositedSceneVO, CanvasMapping, LayerImageMap};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

/// Progress callback: `(progress)` → caller.
pub type ProgressCallback = std::sync::Arc<dyn Fn(&PipelineProgress) + Send + Sync>;

/// Request verbs the Compositor aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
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

impl fmt::Display for CompositorOperationVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::PrepareScene => f.write_str("prepare_scene"),
            Self::IterFrames => f.write_str("iter_frames"),
            Self::BuildFrame => f.write_str("build_frame"),
            Self::SetProgressCallback => f.write_str("set_progress_callback"),
            Self::Cancel => f.write_str("cancel"),
            Self::GetActive => f.write_str("get_active"),
            Self::GetStage => f.write_str("get_stage"),
        }
    }
}

/// One requested Compositor verb and its operands.
#[derive(Clone)]
pub struct CompositorRequestVO {
    /// Verb being requested.
    pub operation: CompositorOperationVO,
    /// PSD source path for `PrepareScene`.
    pub psd_path: Option<FilePath>,
    /// Run work directory for `PrepareScene`.
    pub work_dir: Option<FilePath>,
    /// Prepared scene for `IterFrames`.
    pub scene: Option<CompositedSceneVO>,
    /// Shared prepared scene for `BuildFrame` (avoids cloning per frame).
    pub shared_scene: Option<std::sync::Arc<CompositedSceneVO>>,
    /// Frame index for `BuildFrame`.
    pub frame_index: Option<usize>,
    /// Optional background name overriding the config for this run.
    pub background: Option<String>,
    /// Progress callback for `SetProgressCallback`.
    pub progress_callback: Option<ProgressCallback>,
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
            progress_callback: None,
        }
    }
}

impl CompositorRequestVO {
    /// Build a `PrepareScene` request.
    #[must_use]
    pub fn prepare_scene(psd_path: std::path::PathBuf, work_dir: std::path::PathBuf) -> Self {
        Self {
            operation: CompositorOperationVO::PrepareScene,
            psd_path: Some(FilePath::new(psd_path)),
            work_dir: Some(FilePath::new(work_dir)),
            ..Self::default()
        }
    }

    /// Attach an optional background override to a request.
    #[must_use]
    pub fn with_background(mut self, background: impl Into<String>) -> Self {
        self.background = Some(background.into());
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
