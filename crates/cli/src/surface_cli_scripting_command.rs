//! Thin CLI surface for Scripting diagnostics and manifest generation.

use std::sync::Arc;

use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_vo::{
    ScriptingOperationVO, ScriptingRequestVO, TimelineConfigVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::taxonomy_cli_error::CliError;

/// Delegate Scripting diagnostics to the typed aggregate contract.
pub struct ScriptingCommand {
    orchestrator: Arc<dyn ScriptingAggregate>,
}

impl ScriptingCommand {
    /// Construct a `ScriptingCommand` backed by `orchestrator`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ScriptingAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Return a reference to the underlying `ScriptingAggregate`.
    #[must_use]
    pub fn aggregate(&self) -> &Arc<dyn ScriptingAggregate> {
        &self.orchestrator
    }

    /// Print ordered layer names from one PSD.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if parsing fails or the aggregate omits `layers`.
    pub fn run_parse(&self, file_path: &PsdFilePathVO) -> Result<i32, CliError> {
        let response = self
            .orchestrator
            .execute(ScriptingRequestVO::parse_psd(file_path.clone()))?;
        let layers = response
            .layers
            .ok_or_else(|| CliError::ExecutionFailed("parse_psd returned no layers".to_owned()))?;
        println!("Parsed {} layers from {}:", layers.len(), file_path.value);
        for (index, layer) in layers.iter().enumerate() {
            println!("  {}. {}", index + 1, layer.display_name());
        }
        Ok(0)
    }

    /// Print validated PSD dimensions and layer counts.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if validation fails or the aggregate omits `psd_info`.
    pub fn run_validate(&self, file_path: &PsdFilePathVO) -> Result<i32, CliError> {
        let response = self
            .orchestrator
            .execute(ScriptingRequestVO::validate_psd(file_path.clone()))?;
        let info = response.psd_info.ok_or_else(|| {
            CliError::ExecutionFailed("validate_psd returned no PSD info".to_owned())
        })?;
        println!("Validated {}", file_path.value);
        println!("  Canvas : {} x {} px", info.width, info.height);
        println!(
            "  Layers : {} top-level ({} total including group children)",
            info.top_level_count, info.layer_count
        );
        Ok(0)
    }

    /// Print deterministic layer classifications and reveal styles.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if parsing or classification fails.
    pub fn run_classify(&self, file_path: &PsdFilePathVO) -> Result<i32, CliError> {
        let parse_response = self
            .orchestrator
            .execute(ScriptingRequestVO::parse_psd(file_path.clone()))?;
        let layers = parse_response
            .layers
            .ok_or_else(|| CliError::ExecutionFailed("parse_psd returned no layers".to_owned()))?;
        let classify_response = self
            .orchestrator
            .execute(ScriptingRequestVO::classify_layers(layers))?;
        let classifications = classify_response.classifications.ok_or_else(|| {
            CliError::ExecutionFailed("classify_layers returned no classifications".to_owned())
        })?;
        println!("Classified {} layers:", classifications.len());
        for (index, classification) in classifications.iter().enumerate() {
            println!(
                "  {}. [{}] {} — {}",
                index + 1,
                classification.category,
                classification.reveal_style,
                classification.reason
            );
        }
        Ok(0)
    }

    /// Generate and report one Scripting manifest.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if orchestration fails or no manifest path is returned.
    pub fn run_pipeline(
        &self,
        file_path: &PsdFilePathVO,
        output_path: Option<ManifestPathVO>,
        timeline_config: Option<TimelineConfigVO>,
    ) -> Result<i32, CliError> {
        let mut request = ScriptingRequestVO::new(ScriptingOperationVO::Orchestrate)
            .with_psd_path(file_path.clone());
        if let Some(cfg) = timeline_config {
            request = request.with_config(cfg);
        }
        if let Some(out) = output_path {
            request = request.with_output_path(out);
        }
        let response = self.orchestrator.execute(request)?;
        let manifest_path = response.manifest_path.ok_or_else(|| {
            CliError::ExecutionFailed("orchestrate returned no manifest path".to_owned())
        })?;
        println!("Manifest written to: {}", manifest_path.value);
        Ok(0)
    }
}
