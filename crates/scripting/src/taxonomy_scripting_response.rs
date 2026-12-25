//! `psd-scripting` — Response payloads for the Scripting feature.

use psd_shared::taxonomy_path_vo::ManifestPathVO;

use crate::taxonomy_scripting_request::ScriptingOperationVO;
use crate::taxonomy_scripting_vo::PsdInfoVO;

/// Envelope wrapping the concrete value each Scripting verb returns.
///
/// Field guarantees per verb:
/// - `ValidatePsd`: `psd_info` is `Some`, `manifest_path` is `None`.
/// - `Orchestrate`: `manifest_path` is `Some`, `psd_info` is `None`.
#[derive(Debug, Clone, PartialEq)]
pub struct ScriptingResponseVO {
    /// Executed operation verb.
    pub operation: ScriptingOperationVO,
    /// Validated PSD metadata (`Some` for `ValidatePsd`, `None` otherwise).
    pub psd_info: Option<PsdInfoVO>,
    /// Written manifest path (`Some` for `Orchestrate`, `None` otherwise).
    pub manifest_path: Option<ManifestPathVO>,
}

impl ScriptingResponseVO {
    /// Create an empty response envelope tagged with `operation`.
    #[must_use]
    pub const fn new(operation: ScriptingOperationVO) -> Self {
        Self {
            operation,
            psd_info: None,
            manifest_path: None,
        }
    }
}
