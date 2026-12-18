//! `psd-scripting` — Response payloads for the Scripting feature.
//!
//! AES708: response envelopes carry VO payload fields and expose extractor
//! methods so callers read a specific outcome without matching the enum.

use std::fmt;

use psd_shared::taxonomy_path_vo::ManifestPathVO;
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_request::ScriptingOperationVO;
use crate::taxonomy_scripting_vo::{LayerClassificationVO, LayerVO, PsdInfoVO};
use crate::taxonomy_scripting_entity::TimelineEntity;

/// Envelope wrapping the concrete value each Scripting verb returns.
#[derive(Debug, Clone, PartialEq)]
pub struct ScriptingResponseVO {
    /// Executed operation verb.
    pub operation: ScriptingOperationVO,
    /// Parsed layers (for `ParsePsd`).
    pub layers: Option<Vec<LayerVO>>,
    /// Validated PSD metadata (for `ValidatePsd`).
    pub psd_info: Option<PsdInfoVO>,
    /// Layer classifications (for `ClassifyLayers`).
    pub classifications: Option<Vec<LayerClassificationVO>>,
    /// Generated timeline (for `GenerateTimeline`).
    pub timeline: Option<TimelineEntity>,
    /// Written manifest path (for `GenerateManifest` / `Orchestrate`).
    pub manifest_path: Option<ManifestPathVO>,
}

impl ScriptingResponseVO {
    /// Create an empty response envelope tagged with `operation`.
    #[must_use]
    pub const fn new(operation: ScriptingOperationVO) -> Self {
        Self {
            operation,
            layers: None,
            psd_info: None,
            classifications: None,
            timeline: None,
            manifest_path: None,
        }
    }
}
