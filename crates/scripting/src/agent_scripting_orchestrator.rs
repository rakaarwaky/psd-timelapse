//! Dependency-aware agent driving the single Scripting main stream.
//!
//! The agent owns the `ScriptingAggregate` surface. `orchestrate` delegates to
//! the subsystem protocols directly; the individual per-stage verbs (parse, validate,
//! classify, timeline, manifest) call their subsystem protocols directly. No free
//! `build_*` function lives here (AES405-10).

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
use crate::taxonomy_scripting_vo::ManifestContextVO;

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
            ScriptingOperationVO::ParsePsd => self.execute_parse_psd(request),
            ScriptingOperationVO::ValidatePsd => self.execute_validate_psd(request),
            ScriptingOperationVO::ClassifyLayers => self.execute_classify_layers(request),
            ScriptingOperationVO::GenerateTimeline => self.execute_generate_timeline(request),
            ScriptingOperationVO::GenerateManifest => self.execute_generate_manifest(request),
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

    fn execute_parse_psd(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let psd_path = request
            .psd_path
            .ok_or_else(|| ScriptingError::invalid_request("parse_psd requires psd_path"))?;
        let layers = self.psd_input.load_psd_for_input(&psd_path)?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.layers = Some(layers);
        Ok(response)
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

    fn execute_classify_layers(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let layers = request
            .layers
            .ok_or_else(|| ScriptingError::invalid_request("classify_layers requires layers"))?;
        let classifications = self.layer_classifier.classify_layers(&layers)?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.classifications = Some(classifications);
        Ok(response)
    }

    fn execute_generate_timeline(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let layers = request
            .layers
            .ok_or_else(|| ScriptingError::invalid_request("generate_timeline requires layers"))?;
        let classifications = self.layer_classifier.classify_layers(&layers)?;
        let timeline =
            self.timeline_calculator
                .build_timeline(&layers, &classifications, request.config)?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.timeline = Some(timeline);
        Ok(response)
    }

    fn execute_generate_manifest(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let timeline = request.timeline.ok_or_else(|| {
            ScriptingError::invalid_request("generate_manifest requires timeline")
        })?;
        let mut context = request.manifest_context.ok_or_else(|| {
            ScriptingError::invalid_request("generate_manifest requires manifest_context")
        })?;
        // Resolve the PSD canvas when the context does not carry one but a
        // PSD path is available, so both the manual and orchestrated
        // generate_manifest paths emit the same `canvas` field.
        if context.psd_canvas.is_none()
            && let Some(psd) = &request.psd_path
        {
            let info = self.psd_input.get_psd_info(psd)?;
            context.psd_canvas = Some((info.width as f64, info.height as f64));
        }
        let fps = Some(FrameRate::new(timeline.frame_rate()));
        let psd_path_str = request.psd_path.as_ref().map(|p| p.value.as_str());
        let manifest =
            self.manifest_writer
                .generate_manifest(&timeline, &context, fps, psd_path_str)?;
        let written = self.manifest_writer.create_scripting_manifest(
            &manifest,
            request.output_path.as_ref(),
            psd_path_str,
        )?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.manifest_path = Some(ManifestPathVO::new(written.value));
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
        let context = ManifestContextVO {
            psd_canvas: Some((psd_info.width as f64, psd_info.height as f64)),
            ..ManifestContextVO::from_layers(&layers)
        };
        let resolved_psd_path = psd_path.value.as_str();
        let manifest = self.manifest_writer.generate_manifest(
            &timeline,
            &context,
            Some(FrameRate::new(timeline.frame_rate())),
            Some(resolved_psd_path),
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
