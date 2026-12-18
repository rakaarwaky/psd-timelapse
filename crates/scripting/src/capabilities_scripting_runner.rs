//! Scripting capability implementing the `IScriptingProtocol` seam.
//!
//! Delegates every per-stage verb to the four injected subsystem protocols
//! (AES201 #8: no capability-to-capability imports within the crate).
//! `IScriptingProtocol` exposes only `orchestrate`; the orchestrator calls
//! the subsystem protocols directly for individual stage verbs.

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FrameRate;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol, IScriptingProtocol,
    ITimelineCalculatorProtocol,
};
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{ManifestContextVO, StageProgressCallback, TimelineConfigVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Per-stage Scripting verbs delegated to subsystem protocols.
pub struct ScriptingCapability {
    psd_adapter: Arc<dyn IPsdInputProtocol>,
    layer_classifier: Arc<dyn ILayerClassifierProtocol>,
    timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IScriptingProtocol for ScriptingCapability {
    fn orchestrate(
        &self,
        file_path: &PsdFilePathVO,
        options: Option<TimelineConfigVO>,
        output_path: Option<&ManifestPathVO>,
        stage_progress: Option<&StageProgressCallback>,
    ) -> Result<ManifestPathVO, ScriptingError> {
        let emit = |stage: &str| {
            if let Some(callback) = stage_progress {
                callback.emit(stage);
            }
        };

        emit("parse");
        self.psd_adapter.validate_psd(file_path)?;
        let layers = self.psd_adapter.load_psd_for_input(file_path)?;
        emit("classify");
        let classifications = self.layer_classifier.classify_layers(&layers)?;
        emit("timeline");
        let timeline =
            self.timeline_calculator
                .build_timeline(&layers, &classifications, options)?;
        emit("manifest");
        let context = ManifestContextVO::from_layers(&layers);
        let resolved_psd_path = file_path.value.as_str();
        let manifest = self.manifest_writer.generate_manifest(
            &timeline,
            &context,
            Some(FrameRate::new(timeline.frame_rate())),
            Some(resolved_psd_path),
        )?;
        let written = self.manifest_writer.create_scripting_manifest(
            &manifest,
            output_path,
            Some(resolved_psd_path),
        )?;
        Ok(ManifestPathVO::new(written.value))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ScriptingCapability {
    /// Construct a `ScriptingCapability` from its four injected subsystem protocols.
    #[must_use]
    pub fn new(
        psd_adapter: Arc<dyn IPsdInputProtocol>,
        layer_classifier: Arc<dyn ILayerClassifierProtocol>,
        timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
    ) -> Self {
        Self {
            psd_adapter,
            layer_classifier,
            timeline_calculator,
            manifest_writer,
        }
    }
}
