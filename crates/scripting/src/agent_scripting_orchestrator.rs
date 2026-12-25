//! Dependency-aware agent driving the single Scripting main stream.
//!
//! The agent owns the `ScriptingAggregate` surface. `orchestrate` delegates to
//! the subsystem protocols directly; `validate_psd` calls the PSD input
//! protocol. No free `build_*` function lives here (AES405-10).

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FrameRate;
use psd_shared::taxonomy_path_vo::ManifestPathVO;

use crate::contract_scripting_aggregate::ScriptingAggregate;
use crate::contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol,
    ITimelineCalculatorProtocol,
};
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_request::{ScriptingOperationVO, ScriptingRequestVO};
use crate::taxonomy_scripting_response::ScriptingResponseVO;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Coordinate the Scripting pipeline through injected subsystem protocols.
pub struct ScriptingOrchestrator {
    psd_input: Arc<dyn IPsdInputProtocol>,
    layer_classifier: Arc<dyn ILayerClassifierProtocol>,
    timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ScriptingAggregate for ScriptingOrchestrator {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        match request.operation {
            ScriptingOperationVO::ValidatePsd => self.execute_validate_psd(request),
            ScriptingOperationVO::Orchestrate => self.execute_orchestrate(request),
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ScriptingOrchestrator {
    /// Construct a `ScriptingOrchestrator` from its injected subsystem protocols.
    #[must_use]
    pub fn new(
        psd_input: Arc<dyn IPsdInputProtocol>,
        layer_classifier: Arc<dyn ILayerClassifierProtocol>,
        timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
    ) -> Self {
        Self {
            psd_input,
            layer_classifier,
            timeline_calculator,
            manifest_writer,
        }
    }

    fn execute_validate_psd(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let psd_path = request
            .psd_path
            .ok_or_else(|| ScriptingError::invalid_request("validate_psd requires psd_path"))?;
        self.psd_input.validate_psd(&psd_path)?;
        let info = self.psd_input.get_psd_info(&psd_path)?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.psd_info = Some(info);
        Ok(response)
    }

    fn execute_orchestrate(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let psd_path = request
            .psd_path
            .ok_or_else(|| ScriptingError::invalid_request("orchestrate requires psd_path"))?;
        let emit = |stage: &str| {
            if let Some(callback) = request.stage_progress.as_ref() {
                callback.emit(stage);
            }
        };
        emit("parse");
        self.psd_input.validate_psd(&psd_path)?;
        let psd_info = self.psd_input.get_psd_info(&psd_path)?;
        let layers = self.psd_input.load_psd_for_input(&psd_path)?;
        emit("classify");
        let classifications = self.layer_classifier.classify_layers(&layers)?;
        emit("timeline");
        let timeline =
            self.timeline_calculator
                .build_timeline(&layers, &classifications, request.config)?;
        emit("manifest");
        let resolved_psd_path = psd_path.value.as_str();
        let manifest = self.manifest_writer.generate_manifest(
            &timeline,
            &layers,
            Some((psd_info.width as f64, psd_info.height as f64)),
            Some(resolved_psd_path),
            Some(FrameRate::new(timeline.frame_rate())),
        )?;
        let written = self.manifest_writer.create_scripting_manifest(
            &manifest,
            request.output_path.as_ref(),
            Some(resolved_psd_path),
        )?;
        let manifest_path = ManifestPathVO::new(written.value);
        let mut response = ScriptingResponseVO::new(request.operation);
        response.manifest_path = Some(manifest_path);
        Ok(response)
    }
}
