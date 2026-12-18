//! Job run capability: start a new job end-to-end.
//!
//! Implements `IJobRunProtocol` for the Job feature.

use std::path::Path;

use crate::contract_job_protocol::IJobRunProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::{JobConfigVO, JobOperationVO, JobRegistry, JobRunVO, JobStatusVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that starts a new job end-to-end.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobRun;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRunProtocol for CapabilitiesJobRun {
    /// Start a new job for the given request against the shared registry.
    ///
    /// Returns the record for the newly queued job. Errors if the request
    /// operation is not `Run` or if `input_path` is missing or not an existing file.
    fn run_job(
        &self,
        registry: &JobRegistry,
        request: &JobRequestVO,
        config: &JobConfigVO,
    ) -> Result<JobRunVO, JobError> {
        if request.operation != JobOperationVO::Run {
            return Err(JobError::new(
                "run_job requires JobOperationVO::Run".to_owned(),
            ));
        }
        let input_path = request.input_path.clone().ok_or_else(|| {
            JobError::new("run_job requires input_path on the request".to_owned())
        })?;

        let input = Path::new(&input_path);
        if !input.is_file() {
            return Err(JobError::new(format!(
                "input path is not an existing file: {}",
                input.display()
            )));
        }
        let stem = input
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("untitled");
        let output_dir = config
            .output_dir
            .as_deref()
            .map(Path::new)
            .unwrap_or_else(|| input.parent().unwrap_or_else(|| Path::new(".")));
        let output_path = output_dir
            .join(format!("{stem}.mp4"))
            .to_string_lossy()
            .into_owned();

        let job_id = JobId::generate();
        let run = JobRunVO::new(job_id, JobStatusVO::Queued, &input_path, &output_path);
        registry.insert(run.clone());
        Ok(run)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobRun {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
