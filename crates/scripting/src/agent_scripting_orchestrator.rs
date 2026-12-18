//! Dependency-aware agent driving the single Scripting main stream.
//!
//! The agent owns the `ScriptingAggregate` surface and delegates per-stage verbs
//! to two injected subsystem protocols (AES405-11: `IPsdInputProtocol` and
//! `IScriptingProtocol`). No free `build_*` function lives here (AES405-10).

use std::sync::Arc;

use crate::contract_scripting_aggregate::ScriptingAggregate;
use crate::contract_scripting_protocol::{IPsdInputProtocol, IScriptingProtocol};
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    ManifestContextVO, ScriptingOperationVO, ScriptingRequestVO, ScriptingResponseVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Coordinate the Scripting pipeline through two injected subsystem protocols.
pub struct ScriptingOrchestrator {
    psd_input: Arc<dyn IPsdInputProtocol>,
    capability: Arc<dyn IScriptingProtocol>,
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
    /// Construct a `ScriptingOrchestrator` from its two injected protocols.
    #[must_use]
    pub fn new(
        psd_input: Arc<dyn IPsdInputProtocol>,
        capability: Arc<dyn IScriptingProtocol>,
    ) -> Self {
        Self {
            psd_input,
            capability,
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
        let info = self.capability.validate_psd(&psd_path)?;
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
        let classifications = self.capability.classify_layers(&layers)?;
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
        let timeline = self.capability.generate_timeline(&layers, request.config)?;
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
        let context = match (request.manifest_context, request.layer_bounds) {
            (Some(mut ctx), Some(bounds)) => {
                if ctx.layer_bounds.is_empty() {
                    ctx.layer_bounds = bounds;
                }
                ctx
            }
            (Some(ctx), None) => ctx,
            (None, Some(layer_bounds)) => ManifestContextVO {
                layer_bounds,
                ..ManifestContextVO::default()
            },
            (None, None) => {
                return Err(ScriptingError::invalid_request(
                    "generate_manifest requires manifest_context or layer_bounds",
                ));
            }
        };
        let manifest_path = self.capability.generate_manifest(
            &timeline,
            &context,
            request.output_path.as_ref(),
            request.psd_path.as_ref(),
        )?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.manifest_path = Some(manifest_path);
        Ok(response)
    }

    fn execute_orchestrate(
        &self,
        request: ScriptingRequestVO,
    ) -> Result<ScriptingResponseVO, ScriptingError> {
        let psd_path = request
            .psd_path
            .ok_or_else(|| ScriptingError::invalid_request("orchestrate requires psd_path"))?;
        let manifest_path = self.capability.orchestrate(
            &psd_path,
            request.config,
            request.output_path.as_ref(),
            request.stage_progress.as_ref(),
        )?;
        let mut response = ScriptingResponseVO::new(request.operation);
        response.manifest_path = Some(manifest_path);
        Ok(response)
    }
}
