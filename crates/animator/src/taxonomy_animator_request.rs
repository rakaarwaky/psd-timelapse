//! `psd-animator` — Request payloads for the Animator feature.
//!
//! AES707: request envelopes carry VO payload fields and expose a named
//! constructor per verb so callers never build the struct by hand.

use std::fmt;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;
use serde::{Deserialize, Serialize};

use crate::taxonomy_animator_vo::{AnimatorManifestVO, ProgressCallback};

/// Request verbs the Animator aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum AnimatorOperationVO {
    Orchestrate,
    ReadManifest,
    CalculateTimeline,
    WriteManifest,
}

impl fmt::Display for AnimatorOperationVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Orchestrate => f.write_str("orchestrate"),
            Self::ReadManifest => f.write_str("read_manifest"),
            Self::CalculateTimeline => f.write_str("calculate_timeline"),
            Self::WriteManifest => f.write_str("write_manifest"),
        }
    }
}

/// One requested Animator verb and its operands.
#[derive(Debug, Clone)]
pub struct AnimatorRequestVO {
    pub operation: AnimatorOperationVO,
    pub manifest_path: Option<FilePath>,
    pub animator_manifest: Option<AnimatorManifestVO>,
    pub output_path: Option<FilePath>,
    pub psd_path: Option<FilePath>,
    pub scripting_manifest: Option<ScriptingManifest>,
    pub progress_callback: Option<ProgressCallback>,
}

impl AnimatorRequestVO {
    #[must_use]
    pub fn new(operation: AnimatorOperationVO) -> Self {
        Self {
            operation,
            manifest_path: None,
            animator_manifest: None,
            output_path: None,
            psd_path: None,
            scripting_manifest: None,
            progress_callback: None,
        }
    }

    #[must_use]
    pub fn orchestrate(manifest_path: FilePath) -> Self {
        Self {
            operation: AnimatorOperationVO::Orchestrate,
            manifest_path: Some(manifest_path),
            animator_manifest: None,
            output_path: None,
            psd_path: None,
            scripting_manifest: None,
            progress_callback: None,
        }
    }

    #[must_use]
    pub fn with_progress_callback(mut self, progress_callback: ProgressCallback) -> Self {
        self.progress_callback = Some(progress_callback);
        self
    }

    #[must_use]
    pub fn with_output_path(mut self, output_path: FilePath) -> Self {
        self.output_path = Some(output_path);
        self
    }

    #[must_use]
    pub fn with_psd_path(mut self, psd_path: FilePath) -> Self {
        self.psd_path = Some(psd_path);
        self
    }

    #[must_use]
    pub fn with_manifest_path(mut self, manifest_path: FilePath) -> Self {
        self.manifest_path = Some(manifest_path);
        self
    }

    #[must_use]
    pub fn with_scripting_manifest(mut self, scripting_manifest: ScriptingManifest) -> Self {
        self.scripting_manifest = Some(scripting_manifest);
        self
    }

    #[must_use]
    pub fn with_animator_manifest(mut self, animator_manifest: AnimatorManifestVO) -> Self {
        self.animator_manifest = Some(animator_manifest);
        self
    }
}