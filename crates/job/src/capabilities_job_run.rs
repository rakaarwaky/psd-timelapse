//! Job run capability: start a new job end-to-end.
//!
//! Implements `IJobRunProtocol` for the Job feature.

use std::path::Path;

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::contract_job_protocol::IJobRunProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::{JobConfigVO, JobOperationVO, JobProgressVO, JobRunVO, JobStatusVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that starts a new job end-to-end.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobRun;

// ─── Block 2: Module Contract ───────────────────────────────────────────────
impl IJobRunProtocol for CapabilitiesJobRun {
    /// Start a new job for the given request against the shared registry.
    ///
    /// Returns the record for the newly queued job. Errors if the request
    /// operation is not `Run` or if `input_path` is missing, not an existing file,
    /// or does not have a `.psd` extension.
    fn run_job(
        &self,
        registry: &dyn IJobRegistryProtocol,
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
        if input
            .extension()
            .and_then(|s| s.to_str())
            .is_none_or(|ext| !ext.eq_ignore_ascii_case("psd"))
        {
            return Err(JobError::new(format!(
                "input path must have .psd extension: {}",
                input_path
            )));
        }

        let stem = input
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or("untitled");

        // When output_dir is None, resolve under the XDG data dir:
        // ~/.local/share/psd-timelapse/<stem>-<timestamp>/
        let default_output_dir =
            psd_shared::taxonomy_xdg_paths_vo::XDGPaths::psd_output_dir(stem, None);
        let output_dir: &Path = config
            .output_dir
            .as_deref()
            .map(Path::new)
            .unwrap_or(&default_output_dir);

        // Ensure the output directory exists (error propagated, not swallowed).
        std::fs::create_dir_all(output_dir).map_err(|err| {
            JobError::new(format!(
                "failed to create output directory {}: {err}",
                output_dir.display()
            ))
        })?;

        // Create initial progress snapshot: queued stage, 0 progress
        let job_id = JobId::generate();
        let progress = JobProgressVO::new(job_id, JobStatusVO::Queued.label(), 0, "job queued");

        // Per-job output name so same-stem inputs sharing a dir never overwrite
        // each other's MP4 (BE-S3-003).
        let output_path = crate::utility_job_paths::job_output_mp4(output_dir, stem, &job_id)
            .to_string_lossy()
            .into_owned();

        let run = JobRunVO::new(
            job_id,
            JobStatusVO::Queued,
            &input_path,
            &output_path,
            progress,
        );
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
