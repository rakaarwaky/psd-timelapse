//! `psd-job` — Aggregate response payloads for the Job feature.
//!
//! AES708: response enums carry VO payload fields in their variants and
//! expose an `into_*` extractor per outcome. Each extractor consumes `self`.

use crate::taxonomy_job_vo::{JobListItemVO, JobProgressVO, JobRunVO};

/// Response envelope returned by the Job aggregate.
///
/// One variant per request verb; extractors let callers read a specific
/// outcome without matching on the enum themselves.
#[derive(Debug, Clone)]
pub enum JobResponse {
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

impl JobResponse {
    /// Take the `RunCreated` outcome. Returns `None` if a different verb was served.
    #[must_use]
    pub fn into_run_created(self) -> Option<JobRunVO> {
        match self {
            Self::RunCreated(run) => Some(run),
            _ => None,
        }
    }

    /// Take the `Rendered` outcome. Returns `None` if a different verb was served.
    #[must_use]
    pub fn into_rendered(self) -> Option<JobRunVO> {
        match self {
            Self::Rendered(run) => Some(run),
            _ => None,
        }
    }

    /// Take the `JobList` outcome. Returns an empty list if a different verb was served.
    #[must_use]
    pub fn into_job_list(self) -> Vec<JobListItemVO> {
        match self {
            Self::JobList(items) => items,
            _ => Vec::new(),
        }
    }

    /// Take the `JobStatus` outcome. Returns `None` if a different verb was served.
    #[must_use]
    pub fn into_job_status(self) -> Option<JobProgressVO> {
        match self {
            Self::JobStatus(progress) => Some(progress),
            _ => None,
        }
    }

    /// Take the `Cancelled` outcome. Returns `None` if a different verb was served.
    #[must_use]
    pub fn into_cancelled(self) -> Option<JobListItemVO> {
        match self {
            Self::Cancelled(item) => Some(item),
            _ => None,
        }
    }
}

/// Response envelope returned by the Job aggregate (backward-compatible VO).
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
