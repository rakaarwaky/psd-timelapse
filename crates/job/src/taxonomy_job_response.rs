//! `psd-job` — Aggregate response payloads for the Job feature.
//!
//! AES708: response enums carry VO payload fields in their variants and
//! expose an `into_*` extractor per outcome. Each extractor consumes `self`.

use crate::taxonomy_job_vo::{JobListItemVO, JobProgressVO, JobRunVO};

/// Response envelope returned by the Job aggregate.
///
/// One variant per request verb; callers match the variant for the verb they
/// issued. `Render` returns `Rendered` only on success; a cancelled or failed
/// render surfaces as a `JobError`, never as a misleading `Rendered` record.
#[derive(Debug, Clone)]
pub enum JobResponseVO {
    /// A new job was started.
    RunCreated(JobRunVO),
    /// A queued job finished rendering (MP4 or PNG sequence).
    Rendered(JobRunVO),
    /// A list of job records.
    JobList(Vec<JobListItemVO>),
    /// Live telemetry for a running job.
    JobStatus(JobProgressVO),
    /// A job was cancelled.
    Cancelled(JobListItemVO),
}
