//! `psd-job` — Prepare-scene capability (validate + build the EffectCraft scene).
//!
//! Implements `IJobPrepareProtocol`. The upstream scripting and compositor
//! aggregates are injected by the composition root (`root_job_container`), so
//! this capability never constructs containers or wires the pipeline itself
//! (AES201 scope 8 / AES403, ARCH-S1-002). Queue-time validation and the
//! render auto-prepare policy live in the orchestrator (ARCH-S2-001).

use std::path::Path;
use std::sync::Arc;

use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::taxonomy_compositor_request::CompositorRequestVO;
use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_request::ScriptingRequestVO;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

use crate::contract_job_protocol::IJobPrepareProtocol;
use crate::taxonomy_job_error::JobError;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that validates PSDs and prepares EffectCraft scenes through the
/// injected upstream aggregates.
pub struct CapabilitiesJobPrepare {
    scripting: Arc<dyn ScriptingAggregate>,
    compositor: Arc<dyn CompositorAggregate>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobPrepareProtocol for CapabilitiesJobPrepare {
    /// Validate `input_path` via the injected scripting aggregate.
    fn validate_psd(&self, input_path: &str) -> Result<(), JobError> {
        let request = ScriptingRequestVO::validate_psd(PsdFilePathVO::from(input_path.to_string()));
        self.scripting
            .execute(request)
            .map(|_| ())
            .map_err(|err| JobError::domain(err.to_string()))
    }

    /// Prepare the `.ecproj` scene for `psd_path` in `work_dir` through the
    /// injected compositor aggregate (which drives scripting → animator →
    /// compositor internally).
    fn prepare_scene(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, JobError> {
        std::fs::create_dir_all(work_dir).map_err(|err| {
            JobError::new(format!(
                "cannot create work directory {}: {err}",
                work_dir.display()
            ))
        })?;
        let mut request =
            CompositorRequestVO::prepare_scene(psd_path.to_path_buf(), work_dir.to_path_buf());
        if let Some(config) = transport {
            request = request.with_effectcraft_transport(config);
        }
        let response = self
            .compositor
            .execute(request)
            .map_err(|err| JobError::domain(format!("compositor prepare_scene failed: {err}")))?;
        response
            .into_scene()
            .ok_or_else(|| JobError::new("compositor prepare_scene returned no scene"))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobPrepare {
    /// Construct the capability from its injected upstream aggregates.
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        compositor: Arc<dyn CompositorAggregate>,
    ) -> Self {
        Self {
            scripting,
            compositor,
        }
    }
}
