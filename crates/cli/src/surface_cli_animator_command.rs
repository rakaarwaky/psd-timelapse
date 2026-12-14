//! Thin CLI surface for Animator manifest diagnostics.

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::taxonomy_animator_vo::AnimatorRequestVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_vo::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::taxonomy_cli_error::CliError;

/// Delegate Animator operations to typed Scripting and Animator aggregates.
pub struct AnimatorCommand {
    orchestrator: Arc<dyn AnimatorAggregate>,
}

impl AnimatorCommand {
    /// Construct an `AnimatorCommand` backed by `orchestrator`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn AnimatorAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Run the Animator aggregate pipeline and print its output path.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if orchestration fails or no manifest path is returned.
    pub fn run_pipeline(
        &self,
        manifest_path: FilePath,
        output_path: Option<FilePath>,
        psd_path: Option<FilePath>,
    ) -> Result<i32, CliError> {
        let mut request = AnimatorRequestVO::orchestrate(manifest_path);
        if let Some(out) = output_path {
            request = request.with_output_path(out);
        }
        if let Some(psd) = psd_path {
            request = request.with_psd_path(psd);
        }
        let response = self.orchestrator.execute(request)?;
        let written = response.manifest_path.ok_or_else(|| {
            CliError::ExecutionFailed("Animator orchestrate response has no manifest_path".into())
        })?;
        println!("Animator manifest written to: {}", written.value);
        Ok(0)
    }

    /// Generate a Scripting manifest, then delegate to Animator.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if either Scripting or Animator orchestration fails.
    ///
    /// The same underlying path string is carried through three VO types
    /// (`PsdFilePathVO`, `ManifestPathVO`, `FilePath`); each `with_*`/`new`
    /// is a cheap re-wrap and the chain is intentional VO discipline.
    pub fn run_psd_pipeline(
        &self,
        file_path: PsdFilePathVO,
        scripting: &dyn ScriptingAggregate,
        manifest_output: Option<ManifestPathVO>,
        animator_output: Option<FilePath>,
    ) -> Result<i32, CliError> {
        let mut req = ScriptingRequestVO::new(ScriptingOperationVO::Orchestrate)
            .with_psd_path(file_path.clone());
        if let Some(out) = manifest_output {
            req = req.with_output_path(out);
        }
        let response = scripting.execute(req)?;
        let manifest_path = response.manifest_path.ok_or_else(|| {
            CliError::ExecutionFailed("Scripting orchestrate response has no manifest_path".into())
        })?;
        self.run_pipeline(
            FilePath::new(manifest_path.value),
            animator_output,
            Some(FilePath::new(file_path.value)),
        )
    }
}
