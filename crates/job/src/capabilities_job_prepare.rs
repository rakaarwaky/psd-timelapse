//! `psd-job` — Prepare-scene capability and job request use-cases.
//!
//! Owns the single scripting -> animator -> compositor wiring used to build
//! an `.ecproj` scene for a PSD in a work directory, plus queue-time PSD
//! validation and the render auto-prepare flow so CLI/TUI surfaces stay thin.

use std::path::{Path, PathBuf};
use std::sync::Arc;

use psd_animator::AnimatorContainer;
use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_compositor::CompositorContainer;
use psd_compositor::taxonomy_compositor_constant::ECPROJ_FILE_NAME;
use psd_compositor::taxonomy_compositor_request::CompositorRequestVO;
use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::{ScriptingContainer, ScriptingRequestVO};
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

use crate::contract_job_aggregate::IJobAggregate;
use crate::contract_job_protocol::IJobPrepareProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_response::JobResponseVO;
use crate::taxonomy_job_vo::{JobId, JobOperationVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that validates PSDs and prepares EffectCraft scenes.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobPrepare;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobPrepareProtocol for CapabilitiesJobPrepare {
    /// Validate `input_path` via the scripting stage.
    fn validate_psd(&self, input_path: &str) -> Result<(), JobError> {
        let scripting_container = ScriptingContainer::new();
        let orchestrator = scripting_container.into_orchestrator();
        let request = ScriptingRequestVO::validate_psd(PsdFilePathVO::from(input_path.to_string()));
        orchestrator
            .execute(request)
            .map(|_| ())
            .map_err(|err| JobError::domain(err.to_string()))
    }

    /// Prepare the `.ecproj` scene for `psd_path` in `work_dir`, wiring the
    /// scripting, animator, and compositor containers.
    fn prepare_scene(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, JobError> {
        let scripting_container = ScriptingContainer::new();
        let animator_container = AnimatorContainer::new();
        let compositor_container = CompositorContainer::new().with_aggregates(
            Arc::new(scripting_container.into_orchestrator()) as Arc<dyn ScriptingAggregate>,
            Arc::new(animator_container.into_orchestrator()) as Arc<dyn AnimatorAggregate>,
        );
        let orchestrator = compositor_container
            .orchestrator()
            .ok_or_else(|| JobError::new("compositor orchestrator not available"))?;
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
        let response = orchestrator
            .execute(request)
            .map_err(|err| JobError::domain(format!("compositor prepare_scene failed: {err}")))?;
        response
            .into_scene()
            .ok_or_else(|| JobError::new("compositor prepare_scene returned no scene"))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobPrepare {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}

/// Validate a PSD at queue time through the scripting stage.
///
/// # Errors
///
/// Returns [`JobError`] when the PSD is missing, empty, or corrupt.
pub fn validate_psd_input(input_path: &str) -> Result<(), JobError> {
    CapabilitiesJobPrepare::new().validate_psd(input_path)
}

/// Prepare the `.ecproj` scene for `psd_path` in `work_dir`.
///
/// # Errors
///
/// Returns [`JobError`] when the work directory cannot be created or the
/// compositor stage fails.
pub fn prepare_scene(
    psd_path: &Path,
    work_dir: &Path,
    transport: Option<EffectcraftTransportConfig>,
) -> Result<CompositedSceneVO, JobError> {
    CapabilitiesJobPrepare::new().prepare_scene(psd_path, work_dir, transport)
}

/// Ensure the `.ecproj` for `job_id` exists, auto-preparing the scene when the
/// project is missing.
///
/// # Errors
///
/// Returns [`JobError`] when the job cannot be listed or found or scene
/// preparation fails.
pub fn ensure_job_scene(
    aggregate: &dyn IJobAggregate,
    job_id: &JobId,
    transport: Option<EffectcraftTransportConfig>,
) -> Result<PathBuf, JobError> {
    let list_response = aggregate.execute(JobRequestVO::list())?;
    let JobResponseVO::JobList(items) = list_response else {
        return Err(JobError::new("unexpected response when listing jobs"));
    };
    let item = items
        .iter()
        .find(|item| item.job_id == *job_id)
        .ok_or_else(|| JobError::new(format!("job {job_id} not found")))?;
    let input_path = PathBuf::from(&item.input_path.0);
    let output_path = PathBuf::from(&item.output_path.0);
    let work_dir = output_path
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .or_else(|| {
            input_path
                .parent()
                .filter(|parent| !parent.as_os_str().is_empty())
        })
        .map(Path::to_path_buf)
        .unwrap_or_else(|| PathBuf::from("."));
    let ecproj_path = work_dir.join(ECPROJ_FILE_NAME);
    if !ecproj_path.is_file() {
        prepare_scene(&input_path, &work_dir, transport)?;
    }
    Ok(ecproj_path)
}

/// Execute one parsed job request end-to-end: validate the PSD at queue time
/// and auto-prepare the scene before a render.
///
/// # Errors
///
/// Returns [`JobError`] when validation, preparation, or the aggregate
/// operation fails.
pub fn execute_request(
    aggregate: &dyn IJobAggregate,
    request: JobRequestVO,
) -> Result<JobResponseVO, JobError> {
    if request.operation == JobOperationVO::Run
        && let Some(input_path) = request.input_path.as_deref()
    {
        validate_psd_input(input_path)?;
    }
    if request.operation == JobOperationVO::Render {
        let job_id = request
            .job_id
            .ok_or_else(|| JobError::new("Render request requires job_id"))?;
        ensure_job_scene(aggregate, &job_id, None)?;
        let render_request =
            JobRequestVO::render(job_id, request.render_format.clone()).with_frame(request.frame);
        return aggregate.execute(render_request);
    }
    aggregate.execute(request)
}
