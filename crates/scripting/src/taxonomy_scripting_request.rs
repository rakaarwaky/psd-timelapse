//! `psd-scripting` — Request payloads for the Scripting feature.
//!
//! AES707: request envelopes carry VO payload fields and expose a named
//! constructor per verb so callers never build the struct by hand.

use std::fmt;

use std::collections::HashMap;

use psd_shared::taxonomy_common_vo::Rect2D;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_vo::{LayerVO, ManifestContextVO, PsdInfoVO, StageProgressCallback, TimelineConfigVO};
use crate::taxonomy_scripting_entity::TimelineEntity;
/// Request verbs the Scripting aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ScriptingOperationVO {
    /// Parse ordered top-level layers from a PSD.
    ParsePsd,
    /// Validate a PSD and return metadata.
    ValidatePsd,
    /// Classify ordered layers.
    ClassifyLayers,
    /// Generate a sequential timeline.
    GenerateTimeline,
    /// Serialize a timeline manifest to disk.
    GenerateManifest,
    /// Run the complete validate -> parse -> classify -> timeline -> manifest flow.
    #[default]
    Orchestrate,
}

/// One requested Scripting verb and its operands.
#[derive(Debug, Clone, Default)]
pub struct ScriptingRequestVO {
    /// Requested operation verb.
    pub operation: ScriptingOperationVO,
    /// Optional PSD file path.
    pub psd_path: Option<PsdFilePathVO>,
    /// Optional layer list.
    pub layers: Option<Vec<LayerVO>>,
    /// Optional timeline configuration.
    pub config: Option<TimelineConfigVO>,
    /// Optional timeline entity.
    pub timeline: Option<TimelineEntity>,
    /// Optional full manifest context (names, visibility, bounds, blend modes, mask paths).
    pub manifest_context: Option<ManifestContextVO>,
    /// Optional layer bounds map for manifest generation (used when `manifest_context` is `None`).
    pub layer_bounds: Option<HashMap<String, Rect2D>>,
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

    /// Build a `ParsePsd` request for `psd_path`.
    #[must_use]
    pub fn parse_psd(psd_path: PsdFilePathVO) -> Self {
        Self {
            operation: ScriptingOperationVO::ParsePsd,
            psd_path: Some(psd_path),
            ..Self::default()
        }
    }

    /// Build a `ClassifyLayers` request for `layers`.
    #[must_use]
    pub fn classify_layers(layers: Vec<LayerVO>) -> Self {
        Self {
            operation: ScriptingOperationVO::ClassifyLayers,
            layers: Some(layers),
            ..Self::default()
        }
    }

    /// Build a `GenerateTimeline` request for `layers`.
    #[must_use]
    pub fn generate_timeline(layers: Vec<LayerVO>) -> Self {
        Self {
            operation: ScriptingOperationVO::GenerateTimeline,
            layers: Some(layers),
            ..Self::default()
        }
    }

    /// Build a `GenerateManifest` request for `timeline` and `manifest_context`.
    #[must_use]
    pub fn generate_manifest(
        timeline: TimelineEntity,
        manifest_context: ManifestContextVO,
    ) -> Self {
        Self {
            operation: ScriptingOperationVO::GenerateManifest,
            timeline: Some(timeline),
            manifest_context: Some(manifest_context),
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

    /// Attach a `ManifestContextVO` to this request.
    #[must_use]
    pub fn with_manifest_context(mut self, manifest_context: ManifestContextVO) -> Self {
        self.manifest_context = Some(manifest_context);
        self
    }

    /// Attach a `layer_bounds` map to this request.
    #[must_use]
    pub fn with_layer_bounds(mut self, layer_bounds: HashMap<String, Rect2D>) -> Self {
        self.layer_bounds = Some(layer_bounds);
        self
    }

    /// Attach a `StageProgressCallback` to this request.
    #[must_use]
    pub fn with_stage_progress(mut self, stage_progress: StageProgressCallback) -> Self {
        self.stage_progress = Some(stage_progress);
        self
    }
}
