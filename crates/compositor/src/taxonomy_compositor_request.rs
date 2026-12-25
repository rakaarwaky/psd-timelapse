//! Compositor request payloads and operation vocabulary.
//!
//! `CompositorRequestVO` carries one requested verb and its operands across the
//! aggregate boundary; `CompositorOperationVO` is the verb enum; `ProgressCallback`
//! is the progress-callback alias.

use std::path::PathBuf;

use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_shared::taxonomy_pipeline_state_vo::PipelineProgress;

/// Request verbs the Compositor aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default)]
pub enum CompositorOperationVO {
    /// Plan manifests and resolve the run-static scene description.
    #[default]
    PrepareScene,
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

/// One requested Compositor verb and its operands.
#[derive(Clone)]
pub struct CompositorRequestVO {
    /// Verb being requested.
    pub operation: CompositorOperationVO,
    /// PSD source path for `PrepareScene`.
    pub psd_path: Option<PathBuf>,
    /// Run work directory for `PrepareScene`.
    pub work_dir: Option<PathBuf>,
    /// Optional background name overriding the config for this run.
    pub background: Option<String>,
    /// EffectCraft transport selection override from the CLI
    /// `--effectcraft-transport` flag. When set, overrides
    /// `EFFECTCRAFT_TRANSPORT` env var and the feature-gated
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
