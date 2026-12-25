//! `psd-scripting` — Request payloads for the Scripting feature.

use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_vo::{StageProgressCallback, TimelineConfigVO};

/// Request verbs the Scripting aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ScriptingOperationVO {
    /// Validate a PSD and return metadata.
    ValidatePsd,
    /// Run the complete validate -> parse -> classify -> timeline -> manifest flow.
    #[default]
    Orchestrate,
}

/// One requested Scripting verb and its operands.
#[derive(Debug, Default)]
pub struct ScriptingRequestVO {
    /// Requested operation verb.
    pub operation: ScriptingOperationVO,
    /// Optional PSD file path.
    pub psd_path: Option<PsdFilePathVO>,
    /// Optional timeline configuration.
    pub config: Option<TimelineConfigVO>,
    /// Optional output manifest path.
    pub output_path: Option<ManifestPathVO>,
    /// Optional stage progress callback.
    pub stage_progress: Option<StageProgressCallback>,
}

impl ScriptingRequestVO {
    /// Create a request envelope tagged with `operation` and empty operands.
    #[must_use]
    pub fn new(operation: ScriptingOperationVO) -> Self {
        Self {
            operation,
            ..Self::default()
        }
    }

    /// Build a `ValidatePsd` request for `psd_path`.
    #[must_use]
    pub fn validate_psd(psd_path: PsdFilePathVO) -> Self {
        Self {
            operation: ScriptingOperationVO::ValidatePsd,
            psd_path: Some(psd_path),
            ..Self::default()
        }
    }

    /// Build an `Orchestrate` request for `psd_path`.
    #[must_use]
    pub fn orchestrate(psd_path: PsdFilePathVO) -> Self {
        Self {
            operation: ScriptingOperationVO::Orchestrate,
            psd_path: Some(psd_path),
            ..Self::default()
        }
    }

    /// Attach a `TimelineConfigVO` to this request.
    #[must_use]
    pub fn with_config(mut self, config: TimelineConfigVO) -> Self {
        self.config = Some(config);
        self
    }

    /// Attach an output `ManifestPathVO` to this request.
    #[must_use]
    pub fn with_output_path(mut self, output_path: ManifestPathVO) -> Self {
        self.output_path = Some(output_path);
        self
    }

    /// Attach a `PsdFilePathVO` to this request.
    #[must_use]
    pub fn with_psd_path(mut self, psd_path: PsdFilePathVO) -> Self {
        self.psd_path = Some(psd_path);
        self
    }

    /// Attach a `StageProgressCallback` to this request.
    #[must_use]
    pub fn with_stage_progress(mut self, callback: StageProgressCallback) -> Self {
        self.stage_progress = Some(callback);
        self
    }
}
