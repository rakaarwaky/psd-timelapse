//! `psd-animator` — Response payloads for the Animator feature.
//!
//! AES708: response envelopes carry VO payload fields and expose `into_*`
//! extractor methods so callers read a specific outcome without matching.

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::taxonomy_animator_request::AnimatorOperationVO;
use crate::taxonomy_animator_vo::AnimatorManifestVO;

/// Envelope wrapping the concrete value each Animator verb returns.
#[derive(Debug, Clone, PartialEq)]
pub struct AnimatorResponseVO {
    pub operation: AnimatorOperationVO,
    /// Scripting manifest read from disk (for `ReadManifest`).
    pub scripting_manifest: Option<ScriptingManifest>,
    /// Animator manifest computed from a scripting manifest (for `CalculateTimeline`).
    pub animator_manifest: Option<AnimatorManifestVO>,
    /// Written manifest path (for `WriteManifest` / `Orchestrate`).
    pub manifest_path: Option<FilePath>,
}

impl AnimatorResponseVO {
    #[must_use]
    pub const fn new(operation: AnimatorOperationVO) -> Self {
        Self {
            operation,
            scripting_manifest: None,
            animator_manifest: None,
            manifest_path: None,
        }
    }

    #[must_use]
    pub fn with_scripting_manifest(mut self, value: ScriptingManifest) -> Self {
        self.scripting_manifest = Some(value);
        self
    }

    #[must_use]
    pub fn with_animator_manifest(mut self, value: AnimatorManifestVO) -> Self {
        self.animator_manifest = Some(value);
        self
    }

    #[must_use]
    pub fn with_manifest_path(mut self, path: FilePath) -> Self {
        self.manifest_path = Some(path);
        self
    }
}
